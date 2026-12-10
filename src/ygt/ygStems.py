from typing import (
    Optional,
    List
)
from .ygModel import (
    ygPoint,
    ygGlyph
)
#import copy


class stemFinder:
    #def __init__(self, p1: ygPoint, p2: ygPoint, yg_glyph: ygGlyph) -> None:
    def __init__(self, yg_glyph: ygGlyph) -> None:
        self.yg_glyph = yg_glyph
        self.counter_clockwise = bool(
            self.yg_glyph.yg_font.defaults.get_default("counterclockwise")
        )
        self.contours = []
        contour = []
        points = yg_glyph.points
        for p in points:
            contour.append(p)
            if p.end_of_contour:
                self.contours.append(contour)
                contour = []

    def find_point_by_index(self, i: int, c: List[ygPoint]) -> Optional[ygPoint]:
        """Find the point with index i in contour c. Returns None if not found."""
        for p in c:
            if p.index == i:
                return p
        return None

    def next_point(self, p: ygPoint) -> ygPoint:
        """p a ygPoint object; c a contour. Returns the next point
        on the contour, wrapping if necessary.
        """
        c = self.which_contour(p)
        last_point = c[-1]
        first_point = c[0]
        if p.index < last_point.index:
            result = self.find_point_by_index(p.index + 1, c)
        else:
            result = first_point
        return result

    def prev_point(self, p: ygPoint) -> ygPoint:
        c = self.which_contour(p)
        last_point = c[-1]
        first_point = c[0]
        result = 0
        if p.index > first_point.index:
            result =  self.find_point_by_index(p.index - 1, c)
        else:
            result = last_point
        return result

    def which_contour(self, pt: ygPoint) -> Optional[List[ygPoint]]:
        """Return the contour (list of ygPoint objects) containing pt."""
        for c in self.contours:
            if pt in c:
                return c
        return None
    
    def x_direction(self, pt1: ygPoint, pt2: ygPoint, pt2_is_next: bool = True) -> str:
        #print("pt1 x:", pt1.font_x, "; pt2 x:", pt2.font_x)
        if pt1.font_x == pt2.font_x:
            result = "same"
        elif pt1.font_x < pt2.font_x:
            if pt2_is_next:
                result = "right"
            else:
                result = "left"
        else:
            if pt2_is_next:
                result = "left"
            else:
                result = "right"
        return result


    # def x_direction(self, pt: ygPoint) -> str:
    #     """Find the x direction of a line or curve at the location of
    #     point pt. Returns "left," "right," or "same" if this pt
    #     has the same x location as the next pt.

    #     To do: if the result is going to be "same," try with a
    #     prev_point function (to be supplied).
    #     """
    #     contour = self.which_contour(pt)
    #     next_point = self.next_point(pt, contour)
    #     this_x = pt.font_x
    #     next_x = next_point.font_x
    #     if next_x > this_x:
    #         if self.counter_clockwise:
    #             return "left"
    #         else:
    #             return "right"
    #     elif this_x > next_x:
    #         if self.counter_clockwise:
    #             return "right"
    #         else:
    #             return "left"
    #     # If the points are aligned on this axis we're probably at the end of a stem.
    #     prev_point = self.prev_point(pt, contour)
    #     prev_x = prev_point.font_x
    #     if prev_x < this_x:
    #         if self.counter_clockwise:
    #             return "left"
    #         else:
    #             return "right"
    #     elif this_x < prev_x:
    #         if self.counter_clockwise:
    #             return "right"
    #         else:
    #             return "left"
    #     return "same"

    # def y_direction(self, pt: ygPoint) -> str:
    #     """Find the y direction of a line or curve at the location of
    #     point pt. Returns "up," "down," or "same" if this pt
    #     has the same y location as the next pt.
    #     """
    #     contour = self.which_contour(pt)
    #     next_point = self.next_point(pt, contour)
    #     next_y = next_point.font_y
    #     this_y = pt.font_y
    #     if next_y > this_y:
    #         if self.counter_clockwise:
    #             return "down"
    #         else:
    #             return "up"
    #     elif this_y > next_y:
    #         if self.counter_clockwise:
    #             return "up"
    #         else:
    #             return "down"
    #     prev_point = self.prev_point(pt, contour)
    #     prev_y = prev_point.font_y
    #     if prev_y > this_y:
    #         if self.counter_clockwise:
    #             return "up"
    #         else:
    #             return "down"
    #     elif this_y > prev_y:
    #         if self.counter_clockwise:
    #             return "down"
    #         else:
    #             return "up"
    #     return "same"

    # Now that we've given up distance type, this is no longer useful.
    # def get_color(self) -> str:
    #     """Recommends a distance type for the stem formed by self.high_point
    #     and self.low_point, based on this class's analysis of the stem.
    #     """
    #     result = "graydist"
    #     if self.yg_glyph.axis == "x":
    #         high_y_dir = self.y_direction(self.high_point)
    #         low_y_dir = self.y_direction(self.low_point)
    #         if high_y_dir == "up" and low_y_dir == "down":
    #             result = "blackdist"
    #         elif high_y_dir == "down" and low_y_dir == "up":
    #             result = "whitedist"
    #     else:
    #         high_x_dir = self.x_direction(self.high_point)
    #         low_x_dir = self.x_direction(self.low_point)
    #         if high_x_dir == "right" and low_x_dir == "left":
    #             result = "blackdist"
    #         elif high_x_dir == "left" and low_x_dir == "right":
    #             result = "whitedist"
    #     return result


class keyPointList:
    """
       Survey the points of this glyph and find groups of two or three
       points with the same y value. None of these groups can overlap.
    """
    def __init__(self, g: ygGlyph):
        zones = {"a": (0, 0),
                 "b": (0, 0),
                 "c": (0, 0),
                 "d": (3, 0),
                 "e": (0, 0),
                 "f": (0, 0),
                 "g": (4, 1),
                 "h": (3, 0),
                 "i": (0, 0),
                 "j": (0, 0),
                 }
        self.yg_glyph = g
        self.on_curve_list = []
        for p in g.point_list:
            if p.on_curve:
                self.on_curve_list.append(p)
        self.on_curve_list.sort(key=lambda p: p.font_x)
        self.leftmost_on_curve = self.on_curve_list[0]
        self.rightmost_on_curve = self.on_curve_list[-1]
        self.on_curve_list.sort(key=lambda p: p.font_y, reverse=True)
        self.highest_on_curve = self.on_curve_list[0]
        self.lowest_on_curve = self.on_curve_list[-1]
        self.segment_list = []
        self.triple_segment_list = []
        self.double_segment_list = []
        self.apex_list = []
        self.downpoint_list = []
        # num_points = len(self.on_curve_list)
        sf = stemFinder(g)
        counted_points = []
        # Okay, this is working well, though it's extremely clunky (look out for a better
        # way). We'll need highest and lowest point, and (probably) detection of all apices
        # and (?) nadirs. Next we'll need a way to distinguish incidental segments from
        # significant ones: we're after a list of the defining points for a glyph.
        for p in self.on_curve_list:
            next_point = sf.next_point(p)
            prev_point = sf.prev_point(p)
            # this_list = [prev_point, next_point]
            # if next_point in counted_points:
            #     this_list.remove(next_point)
            # if prev_point in counted_points:
            #     this_list.remove(prev_point)
            # if p in counted_points or not len(this_list):
            #     continue
            # We have an apex if point p is flanked by points (doesn't matter
            # if they're on or off curve) with lower y value.
            if p.font_y > prev_point.font_y and p.font_y > next_point.font_y:
                direction = sf.x_direction(p, prev_point, pt2_is_next=False)
                if direction == "same":
                    direction = sf.x_direction(p, next_point)
                t = self.nearest_cv(p)
                self.segment_list.append((p, "up", direction, t[0], abs(t[1] - p.font_y)))
                counted_points.extend([p, prev_point, next_point])
            # We have a downward point (a nadir?) if point p is flanked by points
            # with higher y value.
            elif p.font_y < prev_point.font_y and p.font_y < next_point.font_y:
                direction = sf.x_direction(p, prev_point, pt2_is_next=False)
                if direction == "same":
                    direction = sf.x_direction(p, next_point)
                t = self.nearest_cv(p)
                self.segment_list.append((p, "dn", direction, t[0], abs(t[1] - p.font_y)))
                counted_points.extend([p, prev_point, next_point])
            # If we've got three on-curve points in a row, they *can* make a triple
            # or a double
            elif next_point.on_curve and prev_point.on_curve:
                #
                if self.near_eq(p.font_y, next_point.font_y) and self.near_eq(p.font_y, prev_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "tr", sf.x_direction(p, next_point), t[0], abs(t[1] - p.font_y)))
                    counted_points.extend([p, next_point, prev_point])
                elif self.near_eq(p.font_y, next_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "db", sf.x_direction(p, next_point), t[0], abs(t[1] - p.font_y)))
                    counted_points.extend([p, next_point])
                elif self.near_eq(p.font_y, prev_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "db", 
                                              sf.x_direction(p, prev_point, pt2_is_next=False),  
                                              t[0], 
                                              abs(t[1] - p.font_y)))
                    counted_points.extend([p, prev_point])                    
            # If only one neighboring point is on-curve, that and p *can* make a double,
            # and ignore the neighboring off-curve point.
            elif next_point.on_curve != prev_point.on_curve:
                on_curve_neighbor = prev_point
                neighbor_is_next = False
                if next_point.on_curve:
                    on_curve_neighbor = next_point
                    neighbor_is_next = True
                if self.near_eq(p.font_y, on_curve_neighbor.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "db", 
                                              sf.x_direction(p, on_curve_neighbor, pt2_is_next=neighbor_is_next),
                                              t[0],
                                              abs(t[1] - p.font_y)))
                    counted_points.extend([p, on_curve_neighbor])
            # Otherwise, the points on either side must be off-curve: the three points
            # can make a double or a triple.
            else:
                if self.near_eq(p.font_y, next_point.font_y) and self.near_eq(p.font_y, prev_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "tr", sf.x_direction(p, next_point), t[0], abs(t[1] - p.font_y)))
                    counted_points.extend([p, next_point, prev_point])
                elif self.near_eq(p.font_y, next_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "db", sf.x_direction(p, next_point), t[0], abs(t[1] - p.font_y)))
                    counted_points.extend([p, next_point])
                elif self.near_eq(p.font_y, prev_point.font_y):
                    t = self.nearest_cv(p)
                    self.segment_list.append((p, "db", sf.x_direction(p, prev_point), t[0], abs(t[1] - p.font_y)))
                    counted_points.extend([p, prev_point])

    def nearest_cv(self, p):
        cv_list = self.yg_glyph.yg_font.cvt.get_list(
            self.yg_glyph,
            type="pos",
            axis="y",
            cat=self.yg_glyph.get_category(),
            suffix=self.yg_glyph.get_suffixes(),
        )
        return self.yg_glyph.yg_font.cvt.get_closest_cv_name_and_val(cv_list, p.font_y)

    def near_eq(self, a: int, b: int, tol: int = 1) -> bool:
        return b in range(a-tol, a+tol)

    def all_segments(self):
        print()
        for sl in self.segment_list:
            print(sl[0].index, sl[1], sl[2], sl[3], sl[4])
        print()
        self.name_points()

    def name_points(self):
        key_points = {"a": {"xheight-overshoot": (1, "down", "top"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "b": {"lc-ascender": (1, None, "top"),
                            "xheight-overshoot": (1, "down", "mid"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "c": {"xheight-overshoot": (1, "down", "top"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "d": {"lc-ascender": (1, None, "top"),
                            "xheight-overshoot": (1, "down", "mid"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "e": {"xheight-overshoot": (1, "down", "top"),
                            "interp2": (1, "up", "mid"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "f": {"lc-ascender": (1, "down", "top"),
                            "xheight": (1, "down", "bar"),
                            "baseline": (1, None, "bottom")},
                      "g": {"xheight-overshoot": (1, "down", "top"),
                            "lc-descender": (1, "up", "bottom"),
                            "interp2": (1, "up", "mid-a"),
                            "interp3": (1, "down", "mid-b")},
                      "h": {"lc-ascender": (1, None, "top"),
                            "xheight-overshoot": (1, "down", "mid"),
                            "baseline": (2, None, "bottom")},
                      "i": {"diacritic-height": (1, "up", "dot"),
                            "lc-minim-height": (1, None, "top"),
                            "baseline": (1, None, "bottom")},
                      "j": {"diacritic-height": (1, "up", "dot"),
                            "lc-minim": (1, None, "top"),
                            "lc-descender": (1, "up", "bottom")},
                      "k": {"lc-ascender": (1, None, "top"),
                            "xheight": (1, None, "mid"),
                            "baseline": (2, None, "bottom")},
                      "l": {"lc-ascender": (1, None, "top"),
                            "baseline": (1, None, "bottom")},
                      "m": {"lc-minim-height": (1, None, "minim"),
                            "xheight-overshoot": (2, "down", "mid"),
                            "baseline": (3, None, "bottom")},
                      "n": {"lc-minim-height": (1, None, "minim"),
                            "xheight-overshoot": (1, "down", "top"),
                            "baseline": (2, None, "bottom")},
                      "o": {"xheight-overshoot": (1, "down", "top"),
                            "baseline-undershoot": (1, "up", "bottom")},
                      "p": {"lc-minim-height": (1, None, "minim"),
                            "xheight-overshoot": (1, "down", "top"),
                            "lc-baseline-undershoot": (1, "up", "baseline"),
                            "lc-descender": (1, None, "bottom")},
                      "q": {"lc-minim-height": (1, None, "minim"),
                            "xheight-overshoot": (1, "down", "top"),
                            "lc-baseline-undershoot": (1, "up", "baseline"),
                            "lc-descender": (1, None, "bottom")},
                      "r": {"lc-minim-height": (1, None, "minim"),
                            "xheight-overshoot": (1, "down", "top"),
                            "baseline": (1, None, "bottom")},
                      "s": {"xheight-overshoot": (1, "down", "top"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "t": {"xheight": (1, "down", "bar"),
                            "lc-baseline-undershoot": (1, "up", "bottom")},
                      "u": {"xheight-overshoot": (2, None, "top"),
                            "lc-baseline-undershoot": (1, "up", "bowl-bottom"),
                            "lc-baseline-undershoot": (1, None, "bottom")},
                      "v": {"xheight": (2, None, "top"),
                            "lc-baseline-undershoot": (1, None, "bottom")},
                      "w": {"xheight": (3, None, "top"),
                            "lc-baseline-undershoot": (2, None, "bottom")},
                      "x": {"xheight": (2, None, "top"),
                            "baseline": (2, None, "bottom")},
                      "y": {"xheight": (2, None, "top"),
                            "lc-descender": (1, "up", "bottom")},
                      "z": {"xheight": (1, "down", "top"),
                            "baseline": (1, "up", "bottom")}
                      }
        for i, p in enumerate(self.segment_list):
            naming = False
            if p[1] == "tr":
                naming = True
            if not naming:
                if p[4] <= 5:
                    naming = True
            if naming:
                pt = p[0]
                x_counter = 0
                # constituents of the point name (delimited by underline):
                # type (tr, db, up, dn)
                # point index
                # nearest cv
                # x index (zero-based)
                label_name = p[1] + "_" + str(i) + "_" + p[3] + "_" + str(x_counter)
                while self.yg_glyph.names.has_name(label_name):
                    x_counter += 1
                    label_name = label_name[0:-1] + str(x_counter)
                self.yg_glyph.names.add(p[0], label_name)




