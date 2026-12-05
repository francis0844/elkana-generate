// Clearance test: one square pin + a bar of holes with
// increasing clearance (per side, in mm). Find the hole where the pin
// slides freely without wobble = "slide" fit; snug-but-goes-in = "press" fit.
//
// Export:  openscad -D 'part="bar"' -o bar.stl clearance_test.scad
//          openscad -D 'part="pin"' -o pin.stl clearance_test.scad

part = "both";              // [both, bar, pin]
clearances = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40];
pin = 10;                   // pin size (mm)
pitch = 17;
bar_t = 5;                  // hole bar thickness
margin = 6;
label_h = 9;

bar_w = len(clearances) * pitch + 2 * margin - (pitch - pin) ;
bar_d = pin + 2 + label_h + 4;

module bar() {
    difference() {
        cube([bar_w, bar_d, bar_t]);
        for (i = [0 : len(clearances) - 1]) {
            c = clearances[i];
            x = margin + i * pitch + pin / 2;
            // through hole, 0.4 mm chamfer at the top so the pin can find it
            translate([x, label_h + 3 + pin / 2, -1]) {
                cube([pin + 2 * c, pin + 2 * c, 2 * bar_t + 2], center = true);
                translate([0, 0, bar_t + 1 - 0.4])
                    linear_extrude(0.41, scale = (pin + 2 * c + 0.8) / (pin + 2 * c))
                        square(pin + 2 * c, center = true);
            }
            // engraved label: clearance in hundredths of a mm (10 = 0.10)
            translate([x, 2.5, bar_t - 0.6])
                linear_extrude(1)
                    text(str(round(c * 100)), size = 5.5, halign = "center",
                         font = "Liberation Sans:style=Bold");
        }
    }
}

module pin_part() {
    // flange on the bed, pin pointing up
    translate([pin / 2 + 3, pin / 2 + 3, 0]) {
        translate([-(pin + 6) / 2, -(pin + 6) / 2, 0]) cube([pin + 6, pin + 6, 2.4]);
        translate([-pin / 2, -pin / 2, 0]) cube([pin, pin, 2.4 + 12]);
    }
}

if (part == "bar") bar();
else if (part == "pin") pin_part();
else { bar(); translate([0, bar_d + 6, 0]) pin_part(); }
