package org.rescuerangers.expansion;

public final class PhysicalInputTest {
    private static void expect(PhysicalInput input, int first, int second) {
        int actualFirst = input.mask(0);
        int actualSecond = input.mask(1);
        if (actualFirst != first || actualSecond != second) {
            throw new AssertionError("Expected masks " + first + ", " + second
                + "; got " + actualFirst + ", " + actualSecond);
        }
    }

    public static void main(String[] args) {
        int a = 1 << 8;
        int up = 1 << 4;
        int left = 1 << 6;

        PhysicalInput input = new PhysicalInput();
        input.connect(1);
        input.connect(2);
        input.press(2, 96, a, true);
        input.press(1, 96, a, true);
        input.axes(2, left);
        input.press(3, 96, a, true);
        input.release(1, 96);
        expect(input, 0, a | left);

        input.press(11, 19, up, false);
        input.press(12, 19, up, false);
        input.release(11, 19);
        expect(input, up, a | left);
        input.disconnect(12);
        expect(input, 0, a | left);

        input.disconnect(1);
        expect(input, 0, a | left);
        input.press(3, 96, a, true);
        expect(input, a, a | left);
        input.axes(2, 0);
        expect(input, a, a);
        input.disconnect(2);
        expect(input, a, 0);

        input.clear();
        expect(input, 0, 0);
        input.connect(4);
        input.press(4, 96, a, true);
        expect(input, 0, a);
        System.out.println("PASS: independent NES ports, keyboard input, and disconnect");
    }
}
