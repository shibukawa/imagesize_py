import os
import unittest
from pathlib import Path

import imagesize

imagedir = os.path.join(os.path.dirname(__file__), "images")
imagedir_bytes = imagedir.encode("utf-8")
bmpfile = os.path.join(imagedir, "test_24.bmp")
bmpfile_bytes = os.path.join(imagedir_bytes, b"test_24.bmp")
ROTATED_JPEG = os.path.join(imagedir, "test-rotated.jpg")
ROTATED_TIFF = os.path.join(imagedir, "test-rotated.tiff")
ROTATED_AVIF = os.path.join(imagedir, "test-rotated.avif")
ROTATED_HEIC = os.path.join(imagedir, "test_rotated.heic")
if not os.path.exists(ROTATED_HEIC):
    ROTATED_HEIC = os.path.join(imagedir, "test-rotated.heic")


class GetTest(unittest.TestCase):
    def test_load_png(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.png"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.jpg"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg2000(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.jp2"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg2000_with_boxes_before_header(self):
        path = os.path.join(imagedir, "issue84.jp2")
        width, height = imagesize.get(path)
        self.assertEqual(width, 1200)
        self.assertEqual(height, 778)

        info = imagesize.get_info(path)
        self.assertEqual(info.width, 1200)
        self.assertEqual(info.height, 778)

    def test_load_gif(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.gif"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_gif_unsigned_dimensions(self):
        from io import BytesIO
        import struct

        with open(os.path.join(imagedir, "test.gif"), "rb") as source:
            data = bytearray(source.read())
        # Enlarge the logical screen without changing the image or pixel data.
        # Both dimensions are unsigned 16-bit values in the GIF descriptor.
        data[6:10] = struct.pack("<HH", 32768, 65535)

        self.assertEqual(imagesize.get(BytesIO(data)), (32768, 65535))
        info = imagesize.get_info(BytesIO(data))
        self.assertEqual((info.width, info.height), (32768, 65535))

    def test_load_bmp(self):
        width, height = imagesize.get(bmpfile)
        self.assertEqual(width, 100)
        self.assertEqual(height, 300)

    def test_load_bmp_core_header(self):
        from io import BytesIO
        import struct

        # BITMAPCOREHEADER (12-byte DIB header) stores the dimensions and
        # bit depth as 16-bit values, unlike later DIB headers.
        dib = struct.pack("<IHHHH", 12, 100, 300, 1, 24)
        offset = 14 + len(dib)
        data = struct.pack("<2sIHHI", b"BM", offset, 0, 0, offset) + dib

        self.assertEqual(imagesize.get(BytesIO(data)), (100, 300))
        info = imagesize.get_info(BytesIO(data))
        self.assertEqual((info.width, info.height), (100, 300))
        self.assertEqual(info.channels, 3)

    def test_bigendian_tiff(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.tiff"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_svg(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.svg"))
        self.assertEqual(width, 90)
        self.assertEqual(height, 60)

    def test_load_svg_float_length(self):
        from io import BytesIO

        filelike = BytesIO(b'<svg width="25.4mm" height="12.7mm" xmlns="http://www.w3.org/2000/svg"></svg>')
        width, height = imagesize.get(filelike)
        self.assertEqual(width, 96)
        self.assertEqual(height, 48)

    def test_littleendian_tiff(self):
        width, height = imagesize.get(os.path.join(imagedir, "multipage_tiff_example.tif"))
        self.assertEqual(width, 800)
        self.assertEqual(height, 600)

    def test_load_svg_pt(self):
        from io import BytesIO

        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="72pt" height="36pt"></svg>'
        width, height = imagesize.get(BytesIO(svg))
        self.assertEqual(width, 96)
        self.assertEqual(height, 48)

    def test_load_svg_single_quoted_size(self):
        from io import BytesIO

        svg = b"<svg xmlns=\"http://www.w3.org/2000/svg\" width='90' height='60'></svg>"
        width, height = imagesize.get(BytesIO(svg))
        self.assertEqual(width, 90)
        self.assertEqual(height, 60)

    def test_load_svg_single_quoted_pt(self):
        from io import BytesIO

        svg = b"<svg xmlns=\"http://www.w3.org/2000/svg\" width='72pt' height='36pt'></svg>"
        width, height = imagesize.get(BytesIO(svg))
        self.assertEqual(width, 96)
        self.assertEqual(height, 48)

    def test_load_svg_ignores_stroke_width(self):
        from io import BytesIO

        svg = (
            b"<svg xmlns=\"http://www.w3.org/2000/svg\" "
            b"width='90' height='60' stroke-width=\"2\"></svg>"
        )
        width, height = imagesize.get(BytesIO(svg))
        self.assertEqual(width, 90)
        self.assertEqual(height, 60)

    def test_load_svg_mismatched_quotes(self):
        from io import BytesIO

        svg = b"<svg xmlns='http://www.w3.org/2000/svg' width=\"90' height='60'></svg>"
        width, height = imagesize.get(BytesIO(svg))
        self.assertEqual(width, -1)
        self.assertEqual(height, -1)

    def test_load_svg_size_of_root_only(self):
        from io import BytesIO

        # The size of a child element is not the size of the image
        child = b'<rect width="10" height="5"/></svg>'
        for root, expected in (
            (b'<svg viewBox="0 0 90 60">', (90, 60)),
            (b'<svg viewBox="-5,-5,90,60">', (90, 60)),
            (b'<svg width="100%" height="100%" viewBox="0 0 90 60">', (90, 60)),
            (b'<svg width="45" viewBox="0 0 90 60">', (45, 30)),
            (b'<svg width="100%" height="1in" viewBox="0 0 90 60">', (144, 96)),
            (b'<svg>', (-1, -1)),
            (b'<svg width="100%" height="100%">', (-1, -1)),
            (b'<svg viewBox="0 0 0 0">', (-1, -1)),
            (b'<svg width="9ex" height="6ex" viewBox="0 0 90 60">', (-1, -1)),
        ):
            with self.subTest(root=root):
                self.assertEqual(imagesize.get(BytesIO(root + child)), expected)

    def test_load_svg_before_root(self):
        from io import BytesIO

        root = b'<svg xmlns="http://www.w3.org/2000/svg" width="90" height="60"></svg>'
        for prolog in (
            b'\xef\xbb\xbf',
            b'\n',
            b'<!-- width="10" height="5" -->\n',
            b'<?plantuml 1.2026.2?>',
            b'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "svg11.dtd">\n',
            b'<?xml version="1.0" encoding="gb2312"?>\n<!-- \xcd\xbc -->',
            b'<?xml version="1.0"?>\n<!--' + b' ' * 5000 + b'-->',
        ):
            with self.subTest(prolog=prolog[:40]):
                self.assertEqual(imagesize.get(BytesIO(prolog + root)), (90, 60))

    def test_load_svg_long_root_tag(self):
        from io import BytesIO

        # Two-byte characters, so that one of them is cut at the end of a read
        for padding in ("\u00e9" * 2000, "x" + "\u00e9" * 2000):
            svg = '<svg data-\u540d="%s" width="90" height="60"></svg>' % padding
            self.assertEqual(imagesize.get(BytesIO(svg.encode("utf-8"))), (90, 60))

    def test_load_svg_reads_limited_header(self):
        from io import BytesIO

        class CountingBytesIO(BytesIO):
            count = 0

            def read(self, size=-1):
                data = super().read(size)
                self.count += len(data)
                return data

        filler = b'x' * 100000
        for svg, expected in (
            # draw.io writes the diagram into an attribute that follows the size
            (b'<svg width="90" height="60" content="' + filler + b'"></svg>', (90, 60)),
            # The size may follow after the limit, so the viewBox is not used
            (b'<svg viewBox="0 0 90 60" content="' + filler + b'" width="9"></svg>', (-1, -1)),
            (b'<svg width="90" content="' + filler + b'" height="60"></svg>', (-1, -1)),
            (b'<!--' + filler + b'--><svg width="90" height="60"></svg>', (-1, -1)),
        ):
            with self.subTest(svg=svg[:40]):
                fhandle = CountingBytesIO(svg)
                self.assertEqual(imagesize.get(fhandle), expected)
                self.assertLessEqual(fhandle.count, 8192)

    def test_load_svg_doctype(self):
        from io import BytesIO

        root = b'<svg width="90" height="60"></svg>'
        fake = b"]><svg width='1' height='2'/>"
        for doctype in (
            b'<!DOCTYPE  svg>',
            b'<!DOCTYPE\nsvg>',
            b'<!DOCTYPE svg SYSTEM "a>[b">',
            b'<!DOCTYPE svg [<!ENTITY a "' + fake + b'">]>',
            b'<!DOCTYPE svg [<!-- don\'t ' + fake + b' -->]>',
            b'<!DOCTYPE svg [<?a ' + fake + b' ?>] >',
        ):
            with self.subTest(doctype=doctype):
                self.assertEqual(imagesize.get(BytesIO(doctype + root)), (90, 60))

    def test_load_svg_prefixed_root(self):
        from io import BytesIO

        svg = b'<s:svg xmlns:s="http://www.w3.org/2000/svg" width="90" height="60"/>'
        self.assertEqual(imagesize.get(BytesIO(svg)), (90, 60))

    def test_load_svg_non_ascii_names(self):
        from io import BytesIO

        # The UTF-8 form of these letters contains the bytes 0xa0 and 0x85
        for letter in ("\u00e0", "\u00c5"):
            for svg in (
                '<svg data-%s="1" width="90" height="60"/>',
                '<?xml version="1.0"?><%s:svg width="90" height="60"/>',
            ):
                with self.subTest(letter=letter, svg=svg):
                    data = (svg % letter).encode("utf-8")
                    self.assertEqual(imagesize.get(BytesIO(data)), (90, 60))

    def test_load_svg_invalid_size(self):
        from io import BytesIO

        for attributes in (
            b'width="' + b'9' * 400 + b'" height="60"',
            b'width="-90" height="60"',
            b'width="9" viewBox="0 0 1e-320 9"',
            b'viewBox="0 0 inf inf"',
            b'viewBox="0 0 nan 60"',
            b'viewBox="0 0 -90 60"',
            b'viewBox="0 0 9_0 60"',
        ):
            with self.subTest(attributes=attributes[:40]):
                svg = b'<svg ' + attributes + b'></svg>'
                self.assertEqual(imagesize.get(BytesIO(svg)), (-1, -1))

    def test_load_xml_other_than_svg(self):
        from io import BytesIO

        xml = b'<?xml version="1.0"?><page width="90" height="60"></page>'
        self.assertEqual(imagesize.get(BytesIO(xml)), (-1, -1))

    def test_load_png_filelike(self):
        """ test_load_png_filelike
        """
        from io import BytesIO

        _ = os.path.join(imagedir, "test.png")
        with open(_, "rb") as fhandle:
            filelike = BytesIO(fhandle.read())

        width, height = imagesize.get(filelike)
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_netpbm(self):
        for test_type in ["test", "test-ascii"]:
            for test_ext in ["pbm", "pgm", "ppm"]:
                test_file = os.path.join(imagedir, "{}.{}".format(test_type, test_ext))
                width, height = imagesize.get(test_file)
                self.assertEqual(width, 65)
                self.assertEqual(height, 20)

    def test_load_png_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.png"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.jpg"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg2000_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.jp2"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_gif_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.gif"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_bmp_bytes(self):
        width, height = imagesize.get(bmpfile_bytes)
        self.assertEqual(width, 100)
        self.assertEqual(height, 300)

    def test_bigendian_tiff_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.tiff"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_svg_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.svg"))
        self.assertEqual(width, 90)
        self.assertEqual(height, 60)

    def test_littleendian_tiff_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"multipage_tiff_example.tif"))
        self.assertEqual(width, 800)
        self.assertEqual(height, 600)

    def test_load_avif(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.avif"))
        self.assertEqual(width, 630)
        self.assertEqual(height, 420)

    def test_load_avif_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.avif"))
        self.assertEqual(width, 630)
        self.assertEqual(height, 420)

    def test_load_heic(self):
        width, height = imagesize.get(os.path.join(imagedir, "test.heic"))
        self.assertEqual(width, 1440)
        self.assertEqual(height, 960)

    def test_load_heic_bytes(self):
        width, height = imagesize.get(os.path.join(imagedir_bytes, b"test.heic"))
        self.assertEqual(width, 1440)
        self.assertEqual(height, 960)

    def test_load_webp_vp8x(self):
        """Test VP8X format WebP file parsing.
        
        VP8X format stores dimensions as (width-1, height-1) in the header,
        so the parser must add 1 to get the actual dimensions.
        """
        width, height = imagesize.get(os.path.join(imagedir, "test_vp8x.webp"))
        self.assertEqual(width, 200)
        self.assertEqual(height, 1)

    def test_load_png_path(self):
        width, height = imagesize.get(Path(imagedir, "test.png"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg_path(self):
        width, height = imagesize.get(Path(imagedir, "test.jpg"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_jpeg2000_path(self):
        width, height = imagesize.get(Path(imagedir, "test.jp2"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_gif_path(self):
        width, height = imagesize.get(Path(imagedir, "test.gif"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_bmp_path(self):
        width, height = imagesize.get(Path(bmpfile))
        self.assertEqual(width, 100)
        self.assertEqual(height, 300)

    def test_bigendian_tiff_path(self):
        width, height = imagesize.get(Path(imagedir, "test.tiff"))
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_svg_path(self):
        width, height = imagesize.get(Path(imagedir, "test.svg"))
        self.assertEqual(width, 90)
        self.assertEqual(height, 60)

    def test_littleendian_tiff_path(self):
        width, height = imagesize.get(Path(imagedir, "multipage_tiff_example.tif"))
        self.assertEqual(width, 800)
        self.assertEqual(height, 600)

    def test_load_jpeg_with_exif_rotation_default(self):
        width, height = imagesize.get(ROTATED_JPEG)
        self.assertEqual(width, 670)
        self.assertEqual(height, 802)

    def test_load_jpeg_with_exif_rotation_disabled(self):
        width, height = imagesize.get(ROTATED_JPEG, exif_rotation=False)
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)


    def test_load_tiff_with_exif_rotation_default(self):
        width, height = imagesize.get(ROTATED_TIFF)
        self.assertEqual(width, 670)
        self.assertEqual(height, 802)

    def test_load_tiff_with_exif_rotation_disabled(self):
        width, height = imagesize.get(ROTATED_TIFF, exif_rotation=False)
        self.assertEqual(width, 802)
        self.assertEqual(height, 670)

    def test_load_heic_with_exif_rotation_default(self):
        width, height = imagesize.get(ROTATED_HEIC)
        info = imagesize.get_info(ROTATED_HEIC, dpi=False, colors=False, channels=False, exif_rotation=False)
        expected = (info.height, info.width) if info.rotation in {5, 6, 7, 8} else (info.width, info.height)
        self.assertEqual((width, height), expected)

    def test_load_heic_with_exif_rotation_disabled(self):
        width, height = imagesize.get(ROTATED_HEIC, exif_rotation=False)
        self.assertEqual(width, 1440)
        self.assertEqual(height, 960)

    def test_load_avif_with_exif_rotation_default(self):
        width, height = imagesize.get(ROTATED_AVIF)
        self.assertEqual(width, 420)
        self.assertEqual(height, 630)

    def test_load_avif_with_exif_rotation_disabled(self):
        width, height = imagesize.get(ROTATED_AVIF, exif_rotation=False)
        self.assertEqual(width, 630)
        self.assertEqual(height, 420)
