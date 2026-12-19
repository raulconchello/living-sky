import dev.livingsky.render.DaylightGrade;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.File;

/**
 * java PaintedLight skyline.png outdir: the painted day skyline under the widget's light, through the app's own
 * DaylightGrade.painted(), each over a plain sky of that light: sunny, partly, overcast, low sun and dusk.
 */
public class PaintedLight {
    public static void main(String[] a) throws Exception {
        BufferedImage in = ImageIO.read(new File(a[0]));
        int W = in.getWidth(), H = in.getHeight();
        Object[][] cases = {
                {"1_sunny", 0.0, 1.0, 0x5f97d8, 0xb9d3ec},
                {"2_partly", 0.25, 1.0, 0x6e9fd6, 0xc4d6e8},
                {"3_overcast", 1.0, 1.0, 0x8f9aa8, 0xc3c9d0},
                {"4_lowsun", 0.0, 0.6, 0x7fa6d6, 0xf2c89a},
                {"5_dusk", 0.0, 0.2, 0x43507a, 0xe59a6c},
        };
        for (Object[] c : cases) {
            int[] px = in.getRGB(0, 0, W, H, null, 0, W);
            DaylightGrade.painted(px, W, H, (Double) c[1], (Double) c[2]);
            BufferedImage out = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
            int t = (Integer) c[3], b = (Integer) c[4];
            for (int y = 0; y < H; y++) {
                double f = (double) y / (H - 1);
                int sr = mixc(t >> 16 & 255, b >> 16 & 255, f), sg = mixc(t >> 8 & 255, b >> 8 & 255, f), sb = mixc(t & 255, b & 255, f);
                for (int x = 0; x < W; x++) {
                    int p = px[y * W + x];
                    double al = (p >>> 24) / 255.0;
                    int r = (int) Math.round((p >> 16 & 255) * al + sr * (1 - al));
                    int g = (int) Math.round((p >> 8 & 255) * al + sg * (1 - al));
                    int bb = (int) Math.round((p & 255) * al + sb * (1 - al));
                    out.setRGB(x, y, r << 16 | g << 8 | bb);
                }
            }
            ImageIO.write(out, "png", new File(a[1], c[0] + ".png"));
        }
    }

    private static int mixc(int a, int b, double f) { return (int) Math.round(a + (b - a) * f); }
}
