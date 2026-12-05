// Stackable drawer unit + top cap.  All sizes in mm.
// Open in OpenSCAD: drag the sliders in the Customizer panel (right side) to change any size.
// Each housing has two rails on top that drop into grooves under the next housing / top cap.
// Build STLs + checks + preview:  .venv/bin/python tools/scad.py designs/stackable_drawer/stackable_drawer.scad

/* [View] */
// What to show / export
part = "assembly"; // [assembly, housing, drawer, top_cap]
// How many units to stack in the assembly view
stack = 2; // [1:1:5]
// How far the bottom drawer is pulled out in the assembly view
pull = 45; // [0:5:90]

/* [Outer size] */
width = 80;   // [40:1:200]
height = 40;  // [20:1:120]
depth = 100;  // [40:1:250]

/* [Housing] */
wall = 2.0;       // [1.2:0.2:4]
top_plate = 2.0;  // [1.2:0.2:4]
floor_t = 3.6;    // [3:0.2:6]

/* [Stacking rails] */
rail_base = 6.0;     // [4:0.5:10]
rail_top = 4.0;      // [2:0.5:8]
rail_h = 2.0;        // [1:0.2:4]
rail_inset = 6.0;    // [4:0.5:15]
groove_clear = 0.3;  // [0.1:0.05:0.6]
groove_depth = 2.4;  // [1.5:0.1:4]
groove_end = 3.0;    // [2:0.5:8]

/* [Drawer] */
side_clear = 0.5;   // [0.2:0.05:1]
top_clear = 0.8;    // [0.3:0.1:1.5]
back_gap = 0.5;     // [0:0.1:2]
drawer_wall = 1.6;  // [1.2:0.2:3]
drawer_floor = 1.6; // [1.2:0.2:3]
drawer_front = 3.0; // [2:0.2:5]
notch_r = 12;       // [6:1:20]

/* [Top cap] */
cap_t = 4.0; // [2:0.5:8]

/* [Hidden] */
placed = false;          // true: draw a part where it sits in the assembly (fit check)
pose = 0;                // drawer pull used by the fit check
fit_poses = [45, 0];
$fn = 96;
eps = 0.01;

// ---------- derived ----------
dw = width - 2 * wall - 2 * side_clear;
dh = (height - top_plate - floor_t) - top_clear;
dd = (depth - wall) - back_gap;

// ---------- pieces ----------
module rail(cx) {
    y0 = groove_end + 0.4; y1 = depth - groove_end - 0.4;
    b = rail_base / 2; t = rail_top / 2;
    // trapezoid rail, 45-degree chamfered ends (no print overhang)
    hull() for (p = [[-b, 0, 0], [b, 0, 0], [-t, rail_h, rail_h], [t, rail_h, rail_h]])
        for (y = [y0 + p[2], y1 - p[2]])
            translate([cx + p[0], y, height + p[1]]) cube(eps, center = true);
}

module groove(cx) {
    slope = (rail_base - rail_top) / 2 / rail_h;
    wo = rail_base / 2 + groove_clear;
    wi = wo - slope * groove_depth;
    translate([0, groove_end, 0]) rotate([-90, 0, 0])
        linear_extrude(depth - 2 * groove_end)
            polygon([[cx - wo, 1], [cx + wo, 1], [cx + wo, 0], [cx + wi, -groove_depth],
                     [cx - wi, -groove_depth], [cx - wo, 0]]);
}

module housing() {
    difference() {
        cube([width, depth, height]);
        translate([wall, -1, floor_t]) cube([width - 2 * wall, depth - wall + 1, height - top_plate - floor_t]);
        for (cx = [rail_inset, width - rail_inset]) groove(cx);
    }
    for (cx = [rail_inset, width - rail_inset]) rail(cx);
}

module drawer() {
    difference() {
        cube([dw, dd, dh]);
        translate([drawer_wall, drawer_front, drawer_floor])
            cube([dw - 2 * drawer_wall, dd - drawer_front - drawer_wall, dh]);
        // finger-pull notch
        translate([dw / 2, -1, dh]) rotate([-90, 0, 0]) cylinder(h = drawer_front + 2, r = notch_r);
    }
}

module top_cap() {
    difference() {
        cube([width, depth, cap_t]);
        for (cx = [rail_inset, width - rail_inset]) groove(cx);
    }
}

// ---------- placement ----------
module drawer_in_place(z, out) { translate([wall + side_clear, back_gap - out, z + floor_t]) drawer(); }

module show(name) {
    if (name == "housing") {
        if (placed) housing();
        else translate([0, 0, depth]) rotate([-90, 0, 0]) housing();   // solid back on the bed, open front up: no bridges, no supports
    } else if (name == "drawer") {
        if (placed) drawer_in_place(0, pose); else drawer();
    } else if (name == "top_cap") {
        if (placed) translate([0, 0, height]) top_cap();
        else translate([0, depth, cap_t]) rotate([180, 0, 0]) top_cap();       // flat top on the bed
    }
}

if (part == "assembly") {
    for (i = [0 : stack - 1]) {
        color("#d4d4d4") translate([0, 0, i * height]) housing();
        color("#f0a050") drawer_in_place(i * height, i == 0 ? pull : 0);
    }
    color("#86acd6") translate([0, 0, stack * height]) top_cap();
} else {
    show(part);
}
