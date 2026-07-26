"""larzgeo - geospatial basics in pure Python. Zero dependencies.

Great-circle distance, bearing, geohashing, bounding boxes, and point-in-polygon.

    from larzgeo import haversine, geohash_encode, point_in_polygon

Part of the Larz stack - https://github.com/larz-scripter/larzgeo
"""

from .geo import (
    bearing,
    bounding_box,
    destination,
    geohash_decode,
    geohash_encode,
    haversine,
    midpoint,
    point_in_polygon,
)

__version__ = "0.1.0"
__all__ = ["haversine", "bearing", "destination", "midpoint", "bounding_box",
           "geohash_encode", "geohash_decode", "point_in_polygon", "__version__"]
