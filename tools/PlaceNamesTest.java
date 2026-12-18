import dev.livingsky.render.PlaceNames;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/**
 * Offline checks of the location line's naming (PlaceNames): composing, Nominatim and Photon parsing, and that a fix
 * with no town (in the sea off Malgrat de Mar) never takes an administrative area's name.
 *
 * usage: ./build.sh test   (runs after TimelineTest)
 */
public class PlaceNamesTest {
    static final List<String> FAILS = new ArrayList<>();

    static void eq(String what, Object got, Object want) {
        if (!Objects.equals(got, want)) FAILS.add(what + ": got " + got + ", want " + want);
    }

    public static void main(String[] a) {
        // compose
        eq("sub + city", PlaceNames.compose("Eselsberg", "Ulm"), "Eselsberg, Ulm");
        eq("city only", PlaceNames.compose("", "Malgrat de Mar"), "Malgrat de Mar");
        eq("sub same as city", PlaceNames.compose("Ulm", "ulm"), "ulm");
        eq("sub only", PlaceNames.compose("Mitte", null), "Mitte");
        eq("nothing", PlaceNames.compose(null, ""), null);

        // Nominatim: a town, a suburb, the sea (error), the sea (country only, as at 41.635, 2.760)
        String town = "{\"address\":{\"town\":\"Malgrat de Mar\",\"county\":\"Maresme\",\"province\":\"Barcelona\",\"state\":\"Catalonia\",\"country\":\"Spain\"}}";
        String suburb = "{\"address\":{\"suburb\":\"Eselsberg\",\"city\":\"Ulm\",\"state\":\"Baden-Württemberg\"}}";
        eq("nominatim town", String.join("|", PlaceNames.parseNominatim(town)), "|Malgrat de Mar");
        eq("nominatim suburb", String.join("|", PlaceNames.parseNominatim(suburb)), "Eselsberg|Ulm");
        eq("nominatim sea (error)", PlaceNames.parseNominatim("{\"error\":\"Unable to geocode\"}"), null);
        eq("nominatim sea (country only)", String.join("|", PlaceNames.parseNominatim("{\"address\":{\"country\":\"Spain\",\"country_code\":\"es\"}}")), "|");

        // Photon: the nearest by distance (not by the response's order), and nothing beyond NEAREST_KM
        String photon = "{\"features\":["
                + "{\"geometry\":{\"coordinates\":[2.7499262,41.6673913]},\"properties\":{\"name\":\"Palafolls\",\"type\":\"city\"}},"
                + "{\"geometry\":{\"coordinates\":[2.7414054,41.6459118]},\"properties\":{\"name\":\"Malgrat de Mar\",\"type\":\"city\"}},"
                + "{\"geometry\":{\"coordinates\":[2.7065933,41.6357256]},\"properties\":{\"name\":\"Santa Susanna\",\"type\":\"city\"}}]}";
        eq("photon nearest (sea off Malgrat)", PlaceNames.parseNearest(photon, 41.635, 2.760), "Malgrat de Mar");
        eq("photon too far", PlaceNames.parseNearest(photon, 41.0, 2.0), null);
        eq("photon empty", PlaceNames.parseNearest("{\"features\":[]}", 41.635, 2.760), null);

        // the platform geocoder found both: no network needed, the name as found
        eq("resolve geocoder", PlaceNames.resolve("Eselsberg", "Ulm", 48.42, 9.95, "en", null, null), "Eselsberg, Ulm");

        if (FAILS.isEmpty()) System.out.println("PlaceNamesTest: ALL OK");
        else {
            for (String f : FAILS) System.out.println("FAIL " + f);
            System.exit(1);
        }
    }
}
