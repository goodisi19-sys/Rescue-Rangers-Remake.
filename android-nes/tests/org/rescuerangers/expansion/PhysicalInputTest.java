package org.rescuerangers.expansion;

public final class PhysicalInputTest {
    private static void expect(PhysicalInput input, int mask) {
        if (input.mask() != mask) {
            throw new AssertionError("Expected input mask " + mask + ", got " + input.mask());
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
        expect(input, a);

        input.axes(1, left);
        input.axes(2, up);
        input.axes(1, 0);
        expect(input, a | up);
        input.axes(1, left);
        input.remove(2);
        expect(input, left);

        input.clear();
        input.release(1, 96);
        expect(input, 0);
        System.out.println("PASS: physical input isolation, device removal, and clear");
    }
}
