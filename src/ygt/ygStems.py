from typing import (
    Optional,
    List
)

CV_DIRECTION = {
    "baseline": "up",
    "cap-baseline-undershoot": "up",
    "cap-height":              "down",
    "cap-height-overshoot":    "down",
    "lc-baseline-undershoot":  "up",
    "xheight":                 "down",
    "xheight-overshoot":       "down"
}

# Classes in this file:

# stemFinder: For analyzing outlines to find stems. It is incomplete, cannot yet pair up
#             the two sides of a stem. But it can determine the direction of a line at a
#             key point, and that's a start.
# keyPointList: Builds a dictionary of eligible points that fall on or near (within five
#               font units of) a CV.

CV_FUZZ = 5

class stemFinder:
    def __init__(self, yg_glyph: "ygGlyph") -> None:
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
        # The contour building code has been checked for correctness.

    def find_point_by_index(self, i: int, c: List["ygPoint"]) -> Optional["ygPoint"]:
        """Find the point with index i in contour c. Returns None if not found."""
        for p in c:
            if p.index == i:
                return p
        return None

    def next_point(self, p: "ygPoint") -> "ygPoint":
        """p a ygPoint object. Returns the next point
        on a contour, wrapping if necessary.
        """
        c = self.which_contour(p)
        last_point = c[-1]
        first_point = c[0]
        if p.index < last_point.index:
            result = self.find_point_by_index(p.index + 1, c)
        else:
            result = first_point
        return result

    def prev_point(self, p: "ygPoint") -> "ygPoint":
        """p a ygPoint object. Returns the previous point
        on a contour, wrapping if necessary.
        """
        c = self.which_contour(p)
        last_point = c[-1]
        first_point = c[0]
        result = 0
        if p.index > first_point.index:
            result =  self.find_point_by_index(p.index - 1, c)
        else:
            result = last_point
        return result

    def which_contour(self, pt: "ygPoint") -> Optional[List["ygPoint"]]:
        """Return the contour (list of ygPoint objects) containing pt.
           Returns None if it fails (but it should never fail)."""
        for c in self.contours:
            if pt in c:
                return c
        return None

    def which_contour_index(self, pt: "ygPoint") -> int:
        for idx, c in enumerate(self.contours):
            if pt in c:
                return idx
        return None
    
    def x_direction(self, pt1: "ygPoint", pt2: "ygPoint", pt2_is_next: bool = True) -> str:
        """A return of "same" means that the test has failed. If the test
           was done on previous point, try with the next point, or vice versa."""
        if pt1.font_x == pt2.font_x:
            result = "same"
        elif pt1.font_x < pt2.font_x:
            if pt2_is_next:
                result = "left"
            else:
                result = "right"
        else:
            if pt2_is_next:
                result = "right"
            else:
                result = "left"
        return result

    def contour_heights(self):
        """Returns a list of tuples: (contour index, rank (a fracional
           part of 1)), sorted from highest to lowest. If the glyph
           contains no outlines, returns an empty list."""
        if len(self.contours) == 0:
            return []

        ys = [p.font_y for c in self.contours for p in c]
        glyph_height = max(ys) - min(ys)

        result = []

        for i, contour in enumerate(self.contours):
            ys = [p.font_y for p in contour]
            highest_point = max(ys)
            lowest_point = min(ys)
            height = highest_point - lowest_point
            rank = height / glyph_height if glyph_height else 0
            # 0. index of contour (to retrieve from self.contours)
            # 1. priority of contour (height as criterion)
            # 2. height
            # 3. highest_point
            # 4. lowest_point
            result.append((i, rank, height, highest_point, lowest_point))
        result.sort(key=lambda t: min(p.font_x for p in self.contours[t[0]]))
        result.sort(key=lambda t: t[1], reverse=True)
        return result


class keyPointList:
    """
       Survey the points of this glyph and find groups of two or three
       points with the same y value. None of these groups can overlap.
    """
    def __init__(self, g):
        self.yg_glyph = g
        self.sf = stemFinder(g)
        self.contours = self.sf.contours
        self.contour_priority = self.sf.contour_heights()
        self.found_cv_dict = {}
        self.segment_dict = {}
        self.segment_list = []
        # Each contour in the glyph is surveyed separately, and a maximum one unique
        # CV point is found on each. When found, the point is stored in found_cv_dict,
        # which has the form {key: [point_list]}, where point_list is ordered from
        # higher to lower priority (the first should have an anchor point, and the
        # subsequent points should be linked to it with shift hints).
        for contour_priority_record in self.contour_priority:
            contour = self.contours[contour_priority_record[0]]
            self.on_curve_list = []
            for p in contour:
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
            self.segment_dict = {} # Note that segment_dict and segment_list are now
            self.segment_list = [] # recording segments only for a contour, not the glyph.
            #self.apex_list = []
            #self.downpoint_list = []
            self._cv_tolerance = 5
            self._align_tolerance = 1
            # num_points = len(self.on_curve_list)
        
            cvt = self.yg_glyph.yg_font.cvt
            for p in self.on_curve_list:
                next_point = self.sf.next_point(p)
                prev_point = self.sf.prev_point(p)
                # We can't handle this situation
                if next_point.font_x < p.font_x > prev_point.font_x:
                    continue
                if next_point.font_x > p.font_x < prev_point.font_x:
                    continue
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
                tol = self.align_tolerance

                # 1 APEX point: Target point is higher than the points on either side
                if prev_point.font_y < p.font_y > next_point.font_y:
                    direction = self.sf.x_direction(p, prev_point)
                    if direction == "same":
                        direction = self.sf.x_direction(p, next_point)
                        # a. Using next point
                        self.add_to_segment_list(p, "up", None, p, next_point, direction, "1a")
                    else:
                        # b. Using prev point
                        self.add_to_segment_list(p, "up", prev_point, p, None, direction, "1b")
                    self.add_to_segment_dict(cvt, p, "up", direction)

                # 2 NADIR point: Target point is lower than the points on either side
                elif prev_point.font_y > p.font_y < next_point.font_y:
                    direction = self.sf.x_direction(p, prev_point)
                    if direction == "same":
                        direction = self.sf.x_direction(p, next_point, pt2_is_next=True)
                        # a. Using next point
                        self.add_to_segment_list(p, "dn", None, p, next_point, direction, "2a")
                    else:
                        # b. Using prev point
                        self.add_to_segment_list(p, "dn", prev_point, p, None, direction, "2b")
                    self.add_to_segment_dict(cvt,p,"dn",direction)

                # 3 Three on-curve points in a row
                elif next_point.on_curve and prev_point.on_curve:
                    # a. All three line up (this shouldn't happen!)
                    if self.near_eq(p.font_y, next_point.font_y, tol) and self.near_eq(p.font_y, prev_point.font_y, tol):
                        direction = self.sf.x_direction(p, prev_point)
                        self.add_to_segment_list(p, "tr", prev_point, p, next_point, direction, "3a")
                        self.add_to_segment_dict(cvt,p,"tr",direction)
                    # b. Target point aligns with next point
                    elif self.near_eq(p.font_y, next_point.font_y, tol):
                        direction = self.sf.x_direction(p, next_point, pt2_is_next=True)
                        if direction != "same":
                            self.add_to_segment_list(p, "db", None, p, next_point, direction, "3b")
                            self.add_to_segment_dict(cvt,p,"db",direction)
                    # c. Target point aligns with previous point
                    elif self.near_eq(p.font_y, prev_point.font_y, tol):
                        direction = self.sf.x_direction(p, prev_point)
                        if direction != "same":
                            self.add_to_segment_list(p, "db", prev_point, p, None, direction, "3c")
                            self.add_to_segment_dict(cvt,p,"db",direction)

                # 4. Only one neighboring point is on-curve
                elif next_point.on_curve != prev_point.on_curve:
                    # a. Previous point is on-curve
                    is_next = False
                    on_curve_neighbor = prev_point
                    # b. Next point is on-curve
                    if next_point.on_curve:
                        is_next = True
                        on_curve_neighbor = next_point
                    if self.near_eq(p.font_y, on_curve_neighbor.font_y, tol):
                        direction = self.sf.x_direction(p, on_curve_neighbor, pt2_is_next = is_next)
                        if is_next:
                            self.add_to_segment_list(p, "db", None, p, on_curve_neighbor, direction, "4b")
                        else:
                            self.add_to_segment_list(p, "dn", on_curve_neighbor, p, None, direction, "4a")
                        self.add_to_segment_dict(cvt,p,"db",direction)

                # 5. Both neighboring points are off-curve
                else:
                    # a. All three points are aligned (the most common situation)
                    if self.near_eq(p.font_y, next_point.font_y, tol) and self.near_eq(p.font_y, prev_point.font_y, tol):
                        direction = self.sf.x_direction(p, prev_point)
                        self.add_to_segment_list(p, "tr", prev_point, p, next_point, direction, "5a")
                        self.add_to_segment_dict(cvt,p,"tr",direction)
                    # b. Target point is aligned with next point
                    elif self.near_eq(p.font_y, next_point.font_y, tol):
                        direction = self.sf.x_direction(p, next_point, pt2_is_next=True)
                        self.add_to_segment_list(p, "db", None, p, next_point, direction, "5b")
                        self.add_to_segment_dict(cvt,p,"db",direction)
                    # c. Target point is aligned with previous point
                    elif self.near_eq(p.font_y, prev_point.font_y, tol):
                        direction = self.sf.x_direction(p, prev_point)
                        self.add_to_segment_list(p, "db", prev_point, p, None, direction, "5c")
                        self.add_to_segment_dict(cvt,p,"db",direction)

            # Last thing for a contour is to record our findings in found_cv_dict.
            cv_keys = self.segment_dict.keys()
            for cv in cv_keys:
                if not cv in self.found_cv_dict:
                    self.found_cv_dict[cv] = [self.segment_dict[cv]]
                else:
                    self.found_cv_dict[cv].append(self.segment_dict[cv])

        
        


        # anchor_CVs is a list of the CVs that control points to have
        # anchor hints attached. The CVs are also keys into
        # self.segment.dict.
        #print("glyph:", self.yg_glyph.gname, len(self.segment_dict))
        # anchor_CVs = self.segment_dict.keys()
        # self.max_stem_width = 60
        # self.min_stem_width = 10
        # d not optimal for point 5 (bottom of bowl) because there's an eligible
        # point elsewhere on the contour. Should we prioritize points on different
        #
        # for kcv in anchor_CVs:
            # Step 1. Find a point (a) in the same contour, (b) within
            # tolerance, (c) with a different direction, and (d) with
            # a compatible type. This should catch glyphs like "c".
            # for test_seg in self.segment_list:
            #     p1 = self.segment_dict[kcv][0]
            #     p1_y = self.segment_dict[kcv][3]
            #     p1_dir = self.segment_dict[kcv][4]
            #     p1_st = self.segment_dict[kcv][1]
            #     p1_ctr = sf.which_contour_index(p1)
            #     p2 = test_seg[3]
            #     p2_y = test_seg[3].font_y
            #     p2_dir = test_seg[5]
            #     p2_st = test_seg[1]
            #     p2_ctr = sf.which_contour_index(p2)
            #     ydiff = abs(p1_y - p2_y)

            #     # Note that p1_y and p2_y must not be equal. We should have a minimum distance between them.
            #     if p1_ctr == p2_ctr and self.stem_in_range(ydiff) and p1_dir != p2_dir and self.segtypes_compatible(p1_st, p2_st):
            #         print(self.yg_glyph.gname, "(", p1.index, p1_y, p1_st, p1_dir, ") (", p2.index, p2_y, p2_st, p2_dir, ")", ydiff)

    def stem_in_range(self, w):
        return self.min_stem_width <= w <= self.max_stem_width

    def segtypes_compatible(self, t1, t2):
        if t1 == t2:
            return t1 == t2
        return t1 in ["db", "dn", "up"] and t2 in ["db", "dn", "up"]

            # try:
            #     stem_direction = CV_DIRECTION[kcv]
            # except KeyError:
            #     continue
            # anchor_point = self.segment_dict[kcv][0]
            # anchor_point_y = anchor_point.font_y

            # candidate_segments = []

            # for seg in self.segment_list:
            #     seg_y = seg[3].font_y
            #     if stem_direction == "down":
            #         if anchor_point_y > seg_y <= anchor_point_y - max_stem_width:
            #             candidate_segments.append(seg)
            #     else:
            #         if anchor_point_y < seg_y >= anchor_point_y + max_stem_width:
            #             candidate_segments.append(seg)

            # if len(candidate_segments) == 0:
            #     continue

            # current_stem_width = max_stem_width + 1
            # current_segment = None
            # for c in candidate_segments:
            #     csy = c[3].font_y
            #     if stem_direction == "down":
            #         print(anchor_point_y, csy, abs(anchor_point_y - csy), stem_direction, self.yg_glyph.gname)
            #         csw = abs(anchor_point_y - csy)
            #     else:
            #         print(anchor_point_y, csy, abs(csy - anchor_point_y), stem_direction, self.yg_glyph.gname)
            #         csw = abs(csy - anchor_point_y)
            #     if csw < current_stem_width:
            #         current_stem_width = csw
            #         current_segment = c

                        

        # At the end of __init__, we have a dict (by cv name) containing all eligible points
        # that are near a cv: segment_dict
        # and a list containing all eligible points together with any info that might be useful
        #     target point index
        #     previous point (if any)
        #     target point
        #     next point (if any)
        #     direction (right or left)
        #     The rule that was used to record the point (in source code) - for debugging
        # Here's how we'll locate the opposite point on the stem:
        #     - Check dict of standard CVs (CV_DIRECTION): if there, find whether we expect
        #       the opposite point to be above ("up") or below ("down")
        #     - Locate the target point in segment_list and record its direction.
        #     - Gather all points from segment_list that have the opposite direction to the target,
        #       store in appropriate list
        #     - Find the point that matches the desired direction and is either next highest or
        #       next lowest.
        #         Refinements: There should be a max stem width, editable by users. Possibly take
        #         all segments that fall within that zone and select the one whose x position is
        #         nearest to that of the point being matched.
        #     - That is our stem. This method is not perfect, but it'll be a start for users.

    @property
    def cv_tolerance(self) -> int:
        return self._cv_tolerance

    @cv_tolerance.setter
    def cv_tolerance(self, val: int):
        if val >= 0:
            self._cv_tolerance = val

    @property
    def align_tolerance(self) -> int:
        return self._align_tolerance

    @align_tolerance.setter
    def align_tolerance(self, val: int):
        if val >= 0:
            self._align_tolerance = val

    def add_to_segment_dict(self, cvt: "ygcvt", p: "ygPoint", segtype: str, direction):
        """Conditionally adds a segment to self.segment_dict. The target point
           must be fairly close (default 5 font units) to a cv. Each cv can
           only be represented once in the dict. If a point is already in the
           dict, we compare the two (their distance from the cv, the type of
           segment in which they are the target, their horizontal size) and
           choose the best one."""
        # segment_list members:
        # 0 point (ygPoint)
        # 1 segtype ("triple", "double" "apex", "nadir")
        # 2 cv value (not index!)
        # 3 y position of point
        # 4 direction (right or left)
        if cvt.cv_near_point(self.yg_glyph, p.font_y, tolerance = self.cv_tolerance):
            cv_and_val = self.nearest_cv(p)
            seg_to_add = (p, segtype, cv_and_val[1], p.font_y, direction)
            if cv_and_val[0] in self.segment_dict:
                old_segment = self.segment_dict[cv_and_val[0]]
                old_diff = abs(old_segment[2] - old_segment[3])
                new_diff = abs(cv_and_val[1] - p.font_y)
                # 1. prefer segment of type "triple" to any other type.
                if seg_to_add[1] != old_segment[1] and seg_to_add[1] == "tr":
                    self.segment_dict[cv_and_val[0]] = seg_to_add
                # 2. Test distance between point and cv for both old and new
                #    values and take whichever is smaller.
                elif new_diff < old_diff:
                    self.segment_dict[cv_and_val[0]] = seg_to_add
                # 3. Test x-distance between flanking points for old and new segments
                #    and take whichever is wider (so e.g. anchor lands on the bowl of
                #    a instead of on the bottom of the vertical stem).
                elif old_diff == new_diff:
                    old_lst_entry = self.find_segment_in_list(old_segment, self.segment_list)
                    new_lst_entry = self.find_segment_in_list(seg_to_add, self.segment_list)
                    if not None in (old_lst_entry[2], old_lst_entry[4], new_lst_entry[2], new_lst_entry[4]):
                        old_seg_width = abs(old_lst_entry[2].font_x - old_lst_entry[4].font_x)
                        new_seg_width = abs(new_lst_entry[2].font_x - new_lst_entry[4].font_x)
                        if new_seg_width > old_seg_width:
                            self.segment_dict[cv_and_val[0]] = seg_to_add
            else:
                self.segment_dict[cv_and_val[0]] = seg_to_add

    def find_segment_in_list(self, seg, lst):
        """find the entry in self.segment_list that matches seg
           (a segment from self.segment_dict) and return it.
           Return None if the search fails (but it should never
           fail)."""
        for t in lst:
            if seg[0].index == t[0]:
                return t
        return None

    def add_to_segment_list(self, p: "ygPoint", segtype: str, prevpt, thispt, nextpt, direction, rule ):
        """Add a segment record to self.segment_list. This list contains all segments, not just
           those that are close to a cv."""
        # 0 index of target point
        # 1 type of segment
        # 2 previous point (None if none)
        # 3 the target point
        # 4 next point (None if none)
        # 5 direction
        # 6 rule
        self.segment_list.append([p.index, segtype, prevpt, thispt, nextpt, direction, rule])

    def nearest_cv(self, p: "ygPoint"):
        """Find the cv closest to a point."""
        cv_list = self.yg_glyph.yg_font.cvt.get_list(
            self.yg_glyph,
            type="pos",
            axis="y",
            cat=self.yg_glyph.get_category(),
            suffix=self.yg_glyph.get_suffixes(),
        )
        return self.yg_glyph.yg_font.cvt.get_closest_cv_name_and_val(cv_list, p.font_y)

    def near_eq(self, a: int, b: int, tol) -> bool:
        """Return true if b is equal to a, or nearly equal (within tolerance tol)"""
        return a-tol <= b <= a+tol


    #opposite_point(anchor_point, self.yg_glyph.points, CV_DIRECTION)

    # def opposite_point(anchor: "ygPoint", points, direction, glyph,
    #                    glyph_set, segments, bounds, upm):
    #     """
    #     direction = -1 for downward
    #     direction = +1 for upward
    #     """
    #     tolerance = upm * 0.002
    #     probe = upm * 0.0002

    #     candidates = [
    #         p for p in points
    #         if p.on_curve
    #         and p.index != anchor.index
    #         and direction * (p.font_y - anchor.font_y) > tolerance
    #     ]

    #     candidates.sort(key=lambda p: (
    #         abs(p.font_x - anchor.font_x),
    #         abs(p.font_y - anchor.font_y)
    #     ))

    #     for p in candidates:
    #         # Probe near the candidate to handle corner points.
    #         for x in (p.font_x, p.font_x - probe, p.font_x + probe):
    #             spans = ink_spans(
    #                 glyph, glyph_set, segments,
    #                 0, x, bounds[1], bounds[3]
    #             )

    #             for bottom, top in spans:
    #                 edge = top if direction > 0 else bottom

    #                 if abs(edge - p.font_y) > tolerance:
    #                     continue

    #                 if bottom - tolerance <= anchor.font_y <= top + tolerance:
    #                     return p

    #     return None
