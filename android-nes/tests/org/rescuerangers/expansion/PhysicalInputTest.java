package org.rescuerangers.expansion;

public final class PhysicalInputTest {
    private static void expect(PhysicalInput input, int port, int mask) {
        if (input.mask(port) != mask) {
            throw new AssertionError("Expected input mask " + mask + ", got " + input.mask(port));
        }
    }

    public static void main(String[] args) {
        int a = 1 << 8;
        int left = 1 << 6;
        int up = 1 << 4;
        PhysicalInput input = new PhysicalInput();
        input.press(1, 96, a);
        input.press(2, 96, a);
        input.release(1, 96);
        expect(input, 0, 0);
        expect(input, 1, a);

        input.axes(1, left);
        input.axes(2, up);
        input.press(3, 96, a);
        expect(input, 0, left);
        expect(input, 1, a | up);

        input.remove(1);
        input.press(3, 96, a);
        expect(input, 0, a);
        expect(input, 1, a | up);

        input.clear();
        input.press(2, 96, a);
        expect(input, 0, 0);
        expect(input, 1, a);
        input.remove(2);
        expect(input, 1, 0);
        System.out.println("PASS: physical input isolation, device removal, and clear");
    }
}
