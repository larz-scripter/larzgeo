"""Geospatial basics - distance, bearing, geohashing, and point-in-polygon.

The handful of geo operations most apps actually need: how far apart are two
lat/lon points (great-circle / haversine), what direction, a bounding box for a
radius query, encode/decode geohashes, and whether a point falls inside a polygon.
Pure Python, no GDAL, no shapely, no dependency.

    from larzgeo import haversine, geohash_encode, point_in_polygon

    haversine(51.5074, -0.1278, 48.8566, 2.3522)      # London->Paris ~343 km
    geohash_encode(57.64911, 10.40744, 11)            # 'u4pruydqqvj'
    point_in_polygon((2, 2), [(0, 0), (0, 4), (4, 4), (4, 0)])   # True
"""

import math

_RADIUS = {"km": 6371.0088, "mi": 3958.7613, "m": 6371008.8, "nmi": 3440.069}
_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"
_BASE32_INDEX = {c: i for i, c in enumerate(_BASE32)}


def haversine(lat1, lon1, lat2, lon2, unit="km"):
    """Great-circle distance between two lat/lon points."""
    r = _RADIUS[unit]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2)
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def bearing(lat1, lon1, lat2, lon2):
    """Initial compass bearing (degrees, 0=N, 90=E) from point 1 to point 2."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def destination(lat, lon, bearing_deg, distance, unit="km"):
    """The point reached from (lat, lon) travelling ``distance`` at
    ``bearing_deg``."""
    r = _RADIUS[unit]
    d = distance / r
    brng = math.radians(bearing_deg)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d)
                   + math.cos(p1) * math.sin(d) * math.cos(brng))
    l2 = l1 + math.atan2(math.sin(brng) * math.sin(d) * math.cos(p1),
                         math.cos(d) - math.sin(p1) * math.sin(p2))
    return (math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180)


def midpoint(lat1, lon1, lat2, lon2):
    """The great-circle midpoint of two points."""
    p1, l1 = math.radians(lat1), math.radians(lon1)
    p2 = math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    bx = math.cos(p2) * math.cos(dl)
    by = math.cos(p2) * math.sin(dl)
    p3 = math.atan2(math.sin(p1) + math.sin(p2),
                    math.sqrt((math.cos(p1) + bx) ** 2 + by ** 2))
    l3 = l1 + math.atan2(by, math.cos(p1) + bx)
    return (math.degrees(p3), (math.degrees(l3) + 540) % 360 - 180)


def bounding_box(lat, lon, radius, unit="km"):
    """A (min_lat, min_lon, max_lat, max_lon) box covering ``radius`` around a
    point - use it to pre-filter before an exact distance check."""
    r = _RADIUS[unit]
    lat_delta = math.degrees(radius / r)
    lon_delta = math.degrees(radius / (r * math.cos(math.radians(lat)))) \
        if math.cos(math.radians(lat)) else 180.0
    return (lat - lat_delta, lon - lon_delta, lat + lat_delta, lon + lon_delta)


def geohash_encode(lat, lon, precision=12):
    """Encode a lat/lon into a geohash string of ``precision`` characters."""
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    geohash = []
    bits = [16, 8, 4, 2, 1]
    bit = 0
    ch = 0
    even = True
    while len(geohash) < precision:
        if even:
            mid = (lon_range[0] + lon_range[1]) / 2
            if lon > mid:
                ch |= bits[bit]
                lon_range[0] = mid
            else:
                lon_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat > mid:
                ch |= bits[bit]
                lat_range[0] = mid
            else:
                lat_range[1] = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            geohash.append(_BASE32[ch])
            bit = 0
            ch = 0
    return "".join(geohash)


def geohash_decode(geohash):
    """Decode a geohash to its center ``(lat, lon)``."""
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    even = True
    for ch in geohash:
        cd = _BASE32_INDEX[ch]
        for mask in (16, 8, 4, 2, 1):
            if even:
                mid = (lon_range[0] + lon_range[1]) / 2
                if cd & mask:
                    lon_range[0] = mid
                else:
                    lon_range[1] = mid
            else:
                mid = (lat_range[0] + lat_range[1]) / 2
                if cd & mask:
                    lat_range[0] = mid
                else:
                    lat_range[1] = mid
            even = not even
    return ((lat_range[0] + lat_range[1]) / 2, (lon_range[0] + lon_range[1]) / 2)


def point_in_polygon(point, polygon):
    """Whether ``point`` (x, y) is inside ``polygon`` (list of (x, y)) - ray
    casting. Works with (lon, lat) or any planar coordinates."""
    x, y = point
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and \
                (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside
