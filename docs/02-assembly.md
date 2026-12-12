# 2. Attaching the display

The display sits in the rectangle printed on the **front** of the board ("2.9in e-paper display mounts here").
Its ribbon cable wraps around the **right-hand edge** of the board and plugs into connector **J2 on the back**.

![Front and back of the board](images/pcb_front.png)

**Plug in and test the display before taping it down**, so you can still move it if the cable doesn't reach
or the screen stays blank.

1. **Open J2.** J2 is the 24-pin connector on the back, near the right edge ("FPC wraps around right edge to J2"
   is printed next to it). Gently lift its locking flap; it opens a few millimetres and stays attached.
2. **Place the panel** face up in the window on the front, with the ribbon cable on the right.
3. **Fold the cable** around the right edge of the board without twisting it, and slide it fully into J2:
   the gold contacts must go all the way in, straight, not at an angle.
4. **Close the flap** so it clamps the cable. The cable should not move when you tug it lightly.
5. **Test it:** follow [3. First-time setup](03-first-time-setup.md) up to the bring-up test, which draws a
   test pattern. If the screen updates, carry on.
6. **Tape the panel down:** put thin double-sided tape on the board inside the window (not on the parts),
   line the panel up with the printed rectangle and press it down. Keep the tape away from the ribbon cable
   where it bends.

Fit a badge clip through the slot at the top centre, or a lanyard through the two corner holes.

## If the display stays blank

- The cable isn't fully inserted or isn't straight: open the flap, reseat it, close the flap.
- The cable is in upside down: the contacts must touch J2's contacts. Look at which side of the cable end
  is gold, and turn it over if needed.
- The bring-up test reports `BUSY never went busy`: the controller isn't answering. That's almost always the
  cable; occasionally a damaged panel.
- Old content stays on the screen when the badge is unplugged. That's normal for e-paper.

Next: [3. First-time setup](03-first-time-setup.md)
