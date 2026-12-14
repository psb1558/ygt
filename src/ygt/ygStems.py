from typing import (
    Optional,
    List
)
# from .ygModel import (
#     ygPoint,
#     ygGlyph
# )
#import copy


class stemFinder:
    #def __init__(self, p1: ygPoint, p2: ygPoint, yg_glyph: ygGlyph) -> None:
    def __init__(self, yg_glyph) -> None:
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

    #def find_point_by_index(self, i: int, c: List[ygPoint]) -> Optional[ygPoint]:
    def find_point_by_index(self, i: int, c):
        """Find the point with index i in contour c. Returns None if not found."""
        for p in c:
            if p.index == i:
                return p
        return None

    #def next_point(self, p: ygPoint) -> ygPoint:
    def next_point(self, p):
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

    #def prev_point(self, p: ygPoint) -> ygPoint:
    def prev_point(self, p):
        c = self.which_contour(p)
        last_point = c[-1]
        first_point = c[0]
        result = 0
        if p.index > first_point.index:
            result =  self.find_point_by_index(p.index - 1, c)
        else:
            result = last_point
        return result

    #def which_contour(self, pt: ygPoint) -> Optional[List[ygPoint]]:
    def which_contour(self, pt):
        """Return the contour (list of ygPoint objects) containing pt."""
        for c in self.contours:
            if pt in c:
                return c
        return None
    
    #def x_direction(self, pt1: ygPoint, pt2: ygPoint, pt2_is_next: bool = True) -> str:
    def x_direction(self, pt1, pt2, pt2_is_next: bool = True) -> str:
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


class keyPointList:
    """
       Survey the points of this glyph and find groups of two or three
       points with the same y value. None of these groups can overlap.
    """
    def __init__(self, g):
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
        # The leftmost and rightmost on-curve points
        self.leftmost_on_curve = self.on_curve_list[0]
        self.rightmost_on_curve = self.on_curve_list[-1]
        self.on_curve_list.sort(key=lambda p: p.font_y, reverse=True)
        # The highest and lowest on-curve points (vertical extremes of the glyph)
        self.highest_on_curve = self.on_curve_list[0]
        self.lowest_on_curve = self.on_curve_list[-1]
        self.segment_dict = {}
        self.apex_list = []
        self.downpoint_list = []
        # num_points = len(self.on_curve_list)
        sf = stemFinder(g)
        cvt = self.yg_glyph.yg_font.cvt
        for p in self.on_curve_list:
            next_point = sf.next_point(p)
            prev_point = sf.prev_point(p)
            # The checks performed each time we might append to segment_list:
            #
            # Check if two or three points (including at least one on-curve point) are
            # aligned (or nearly so) on the vertical axis (done)
            #
            # Check if the resulting point is within 5 units of a cv that is valid
            # for this glyph (done)
            #
            # Check if there is already an entry in segment_list with the same control value
            # as this one. If there is:
            #      Check if the point in this one is closer to the cv value than the one in
            #      segment_list.
            #           if closer: replace the one in segment_list with this one
            #           else: discard this one.
            #if p.font_y > prev_point.font_y and p.font_y > next_point.font_y:
            if prev_point.font_y < p.font_y > next_point.font_y:
                direction = sf.x_direction(p, prev_point, pt2_is_next=False)
                # print(direction)
                if direction in [ "right", "same" ]:
                    direction = sf.x_direction(p, next_point)
                    self.add_to_segment_dict(cvt, p, "up")
            # We have a downward point (a nadir?) if point p is flanked by points
            # with higher y value.
            elif p.font_y < prev_point.font_y and p.font_y < next_point.font_y:
                direction = sf.x_direction(p, prev_point, pt2_is_next=False)
                if direction == "same":
                    direction = sf.x_direction(p, next_point)
                self.add_to_segment_dict(cvt,p,"dn")
            # If we've got three on-curve points in a row, they *can* make a triple
            # or a double
            elif next_point.on_curve and prev_point.on_curve:
                #
                if self.near_eq(p.font_y, next_point.font_y) and self.near_eq(p.font_y, prev_point.font_y):
                    self.add_to_segment_dict(cvt,p,"tr")
                elif self.near_eq(p.font_y, next_point.font_y):
                    self.add_to_segment_dict(cvt,p,"db")
                elif self.near_eq(p.font_y, prev_point.font_y):
                    self.add_to_segment_dict(cvt,p,"db")
            # If only one neighboring point is on-curve, that and p *can* make a double,
            # and ignore the neighboring off-curve point.
            elif next_point.on_curve != prev_point.on_curve:
                on_curve_neighbor = prev_point
                neighbor_is_next = False
                if next_point.on_curve:
                    on_curve_neighbor = next_point
                    neighbor_is_next = True
                if self.near_eq(p.font_y, on_curve_neighbor.font_y):
                    self.add_to_segment_dict(cvt,p,"db")
            # Otherwise, the points on either side must be off-curve: the three points
            # can make a double or a triple.
            else:
                if self.near_eq(p.font_y, next_point.font_y) and self.near_eq(p.font_y, prev_point.font_y):
                    self.add_to_segment_dict(cvt,p,"tr")
                elif self.near_eq(p.font_y, next_point.font_y):
                    self.add_to_segment_dict(cvt,p,"db")
                elif self.near_eq(p.font_y, prev_point.font_y):
                    self.add_to_segment_dict(cvt,p,"db")

    def add_to_segment_dict(self, cvt, p, segtype):
        # segment_list members:
        # 0 point (ygPoint)
        # 1 segtype ("triple", "double" "apex", "nadir")
        # 2 cv value (not index!)
        # 3 y position of point
        if cvt.cv_near_point(self.yg_glyph, p.font_y):
            t = self.nearest_cv(p)
            seg_to_add = (p, segtype, t[1], p.font_y)
            if t[0] in self.segment_dict:
                s = self.segment_dict[t[0]]
                old_diff = abs(s[2] - s[3])
                new_diff = abs(t[1] - p.font_y)
                if new_diff < old_diff:
                    self.segment_dict[t[0]] = seg_to_add
            else:
                self.segment_dict[t[0]] = seg_to_add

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
        # return b in range(a-tol, a+tol)
        return a-tol <= b <= a+tol

    def all_segments(self):
        print()
        kk = self.segment_dict.keys()
        for k in kk:
            s = self.segment_dict[k]
            print(k, s[0].index, s[1], s[2], s[3])
        print()
        #self.name_points()

    def cv_segments(self):
        cvt = self.yg_glyph.yg_font.cvt

