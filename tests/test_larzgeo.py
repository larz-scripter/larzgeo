"""larzgeo test suite - pure stdlib unittest, zero dependencies."""

import unittest

from larzgeo import (
    bearing,
    bounding_box,
    destination,
    geohash_decode,
    geohash_encode,
    haversine,
    midpoint,
    point_in_polygon,
)

LONDON = (51.5074, -0.1278)
PARIS = (48.8566, 2.3522)


class TestDistance(unittest.TestCase):
    def test_one_degree_equator(self):
        # ~111.19 km per degree of longitude at the equator
        self.assertAlmostEqual(haversine(0, 0, 0, 1), 111.19, places=1)

    def test_london_paris(self):
        d = haversine(*LONDON, *PARIS)
        self.assertTrue(340 < d < 345)         # ~343 km

    def test_zero_distance(self):
        self.assertAlmostEqual(haversine(10, 20, 10, 20), 0.0)

    def test_units(self):
        km = haversine(*LONDON, *PARIS, unit="km")
        mi = haversine(*LONDON, *PARIS, unit="mi")
        self.assertAlmostEqual(km / mi, 1.609, places=2)


class TestBearing(unittest.TestCase):
    def test_north(self):
        self.assertAlmostEqual(bearing(0, 0, 1, 0), 0.0, places=1)

    def test_east(self):
        self.assertAlmostEqual(bearing(0, 0, 0, 1), 90.0, places=1)

    def test_south(self):
        self.assertAlmostEqual(bearing(1, 0, 0, 0), 180.0, places=1)


class TestDestinationMidpoint(unittest.TestCase):
    def test_destination_roundtrip(self):
        lat, lon = destination(51.5, -0.1, 90, 100)     # 100 km east
        back = haversine(51.5, -0.1, lat, lon)
        self.assertAlmostEqual(back, 100.0, places=1)

    def test_midpoint(self):
        mlat, mlon = midpoint(0, 0, 0, 10)
        self.assertAlmostEqual(mlat, 0.0, places=4)
        self.assertAlmostEqual(mlon, 5.0, places=3)


class TestBoundingBox(unittest.TestCase):
    def test_box_contains_point_edge(self):
        lat, lon = 40.0, -74.0
        min_lat, min_lon, max_lat, max_lon = bounding_box(lat, lon, 10)
        self.assertTrue(min_lat < lat < max_lat)
        self.assertTrue(min_lon < lon < max_lon)
        # a point ~5km away should be inside the 10km box
        near_lat, near_lon = destination(lat, lon, 0, 5)
        self.assertTrue(min_lat <= near_lat <= max_lat)


class TestGeohash(unittest.TestCase):
    def test_known_vector(self):
        self.assertEqual(geohash_encode(57.64911, 10.40744, 11), "u4pruydqqvj")

    def test_precision(self):
        self.assertEqual(len(geohash_encode(40.0, -74.0, 8)), 8)

    def test_roundtrip(self):
        lat, lon = 37.7749, -122.4194
        gh = geohash_encode(lat, lon, 9)
        dlat, dlon = geohash_decode(gh)
        self.assertAlmostEqual(dlat, lat, places=3)
        self.assertAlmostEqual(dlon, lon, places=3)

    def test_prefix_proximity(self):
        a = geohash_encode(40.0, -74.0, 6)
        b = geohash_encode(40.001, -74.001, 6)
        self.assertEqual(a[:4], b[:4])         # nearby points share a prefix


class TestPointInPolygon(unittest.TestCase):
    def _square(self):
        return [(0, 0), (0, 4), (4, 4), (4, 0)]

    def test_inside(self):
        self.assertTrue(point_in_polygon((2, 2), self._square()))

    def test_outside(self):
        self.assertFalse(point_in_polygon((5, 5), self._square()))
        self.assertFalse(point_in_polygon((-1, 2), self._square()))

    def test_concave(self):
        poly = [(0, 0), (4, 0), (4, 4), (2, 2), (0, 4)]   # arrow/concave
        self.assertTrue(point_in_polygon((1, 1), poly))
        self.assertFalse(point_in_polygon((2, 3.5), poly))


if __name__ == "__main__":
    unittest.main()
