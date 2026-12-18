package dev.livingsky.render;

import java.net.URLEncoder;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The location line's name, OpenStreetMap half (pure Java, so the desktop tools run the same chain): Nominatim for
 * the suburb and town at the point; with no town there (the coarse fix fell in the sea or in open country) the nearest
 * town from Photon, else a fallback (the hand-drawn place). Never a province or state: Spanish provinces share their
 * capital's name, so a coarse fix in the sea off Malgrat de Mar would otherwise read "Barcelona".
 */
public final class PlaceNames {
    private PlaceNames() {}

    /** km: how far the nearest town may be. */
    public static final double NEAREST_KM = 10;

    /**
     * Completes what the platform geocoder found (sub, city: null or empty when it had nothing) and composes the name.
     * @param fallbackCity the town to show when no town is found (the hand-drawn place containing the point), or null
     * @param log          failures are appended here (may be null)
     * @return "Sub, City", "City", "Sub", or null
     */
    public static String resolve(String sub, String city, double lat, double lon, String lang, String fallbackCity, StringBuilder log) {
        if (empty(sub) || empty(city)) {
            try {
                String[] n = parseNominatim(Sources.get(nominatimUrl(lat, lon, lang), 12000));
                if (n != null) {
                    if (empty(sub)) sub = n[0];
                    if (empty(city)) city = n[1];
                }
            } catch (Exception e) {
                if (log != null) log.append("nominatim: ").append(e.getMessage()).append(". ");
            }
        }
        if (empty(city)) {   // no town at the point: name the nearest one, and no suburb (it would not belong to it)
            sub = null;
            try {
                city = parseNearest(Sources.get(photonUrl(lat, lon, lang), 12000), lat, lon);
            } catch (Exception e) {
                if (log != null) log.append("nearest town: ").append(e.getMessage()).append(". ");
            }
            if (empty(city)) city = fallbackCity;
        }
        return compose(sub, city);
    }

    /** "Sub, City", "City" (sub empty or the same), "Sub" alone, or null when both are empty. */
    public static String compose(String sub, String city) {
        if (empty(city)) return empty(sub) ? null : sub;
        return !empty(sub) && !sub.equalsIgnoreCase(city) ? sub + ", " + city : city;
    }

    static String nominatimUrl(double lat, double lon, String lang) throws Exception {
        return String.format(Locale.US, "https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=%.4f&lon=%.4f&zoom=14&accept-language=", lat, lon)
                + URLEncoder.encode(lang, "UTF-8");
    }

    /** Photon's reverse search for towns and villages around the point (it knows only these languages). */
    static String photonUrl(double lat, double lon, String lang) {
        String l = lang.equals("en") || lang.equals("de") || lang.equals("fr") ? "&lang=" + lang : "";
        return String.format(Locale.US, "https://photon.komoot.io/reverse?lat=%.4f&lon=%.4f&layer=city&radius=%.0f&limit=5", lat, lon, NEAREST_KM) + l;
    }

    /** {suburb, town} at the point ("" when absent), or null when there is no address (in the sea). */
    public static String[] parseNominatim(String json) {
        Map<String, Object> a = Json.obj(Json.obj(Json.parse(json)), "address");
        if (a == null) return null;
        return new String[]{first(a, "suburb", "city_district", "quarter"), first(a, "city", "town", "village", "municipality")};
    }

    /** The name of the nearest feature within NEAREST_KM of a Photon response, or null. */
    public static String parseNearest(String json, double lat, double lon) {
        List<Object> fs = Json.arr(Json.obj(Json.parse(json)), "features");
        String best = null;
        double bd = Double.MAX_VALUE;
        if (fs != null) for (Object fo : fs) {
            Map<String, Object> f = Json.obj(fo);
            String name = Json.str(Json.obj(f, "properties"), "name", "");
            List<Object> c = Json.arr(Json.obj(f, "geometry"), "coordinates");
            if (name.isEmpty() || c == null || c.size() < 2 || !(c.get(0) instanceof Double) || !(c.get(1) instanceof Double)) continue;
            double d = km(lat, lon, (Double) c.get(1), (Double) c.get(0));
            if (d <= NEAREST_KM && d < bd) { bd = d; best = name; }
        }
        return best;
    }

    private static String first(Map<String, Object> m, String... keys) {
        for (String k : keys) {
            String v = Json.str(m, k, "");
            if (!v.isEmpty()) return v;
        }
        return "";
    }

    static boolean empty(String s) { return s == null || s.isEmpty(); }

    static double km(double lat1, double lon1, double lat2, double lon2) {
        double p1 = Math.toRadians(lat1), p2 = Math.toRadians(lat2), dp = p2 - p1, dl = Math.toRadians(lon2 - lon1);
        double a = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) * Math.sin(dl / 2);
        return 2 * 6371.0 * Math.asin(Math.min(1, Math.sqrt(a)));
    }
}
