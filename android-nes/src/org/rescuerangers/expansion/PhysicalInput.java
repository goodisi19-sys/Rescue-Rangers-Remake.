package org.rescuerangers.expansion;

import java.util.HashMap;

final class PhysicalInput {
    private static final class Device {
        final int id;
        final HashMap<Integer, Integer> keys = new HashMap<>();
        int axes;

        Device(int id) {
            this.id = id;
        }

        int mask() {
            int result = axes;
            for (int keyMask : keys.values()) result |= keyMask;
            return result;
        }
    }

    private final Device[] controllers = new Device[2];
    private final HashMap<Integer, Device> keyboards = new HashMap<>();

    void connect(int id) {
        if (controller(id) != null) return;
        for (int port = 0; port < controllers.length; port++) {
            if (controllers[port] == null) {
                controllers[port] = new Device(id);
                return;
            }
        }
    }

    private Device controller(int id) {
        for (Device device : controllers) {
            if (device != null && device.id == id) return device;
        }
        return null;
    }

    void press(int id, int key, int mask, boolean gamepad) {
        if (gamepad) {
            connect(id);
            Device device = controller(id);
            if (device != null) device.keys.put(key, mask);
        } else {
            Device keyboard = keyboards.get(id);
            if (keyboard == null) {
                keyboard = new Device(id);
                keyboards.put(id, keyboard);
            }
            keyboard.keys.put(key, mask);
        }
    }

    void release(int id, int key) {
        Device device = controller(id);
        if (device != null) device.keys.remove(key);
        Device keyboard = keyboards.get(id);
        if (keyboard != null) keyboard.keys.remove(key);
    }

    void axes(int id, int mask) {
        connect(id);
        Device device = controller(id);
        if (device != null) device.axes = mask;
    }

    void disconnect(int id) {
        for (int port = 0; port < controllers.length; port++) {
            Device device = controllers[port];
            if (device != null && device.id == id) controllers[port] = null;
        }
        keyboards.remove(id);
    }

    void clear() {
        keyboards.clear();
        for (Device device : controllers) {
            if (device == null) continue;
            device.keys.clear();
            device.axes = 0;
        }
    }

    int mask(int port) {
        Device controller = controllers[port];
        int result = controller == null ? 0 : controller.mask();
        if (port == 0) {
            for (Device keyboard : keyboards.values()) result |= keyboard.mask();
        }
        return result;
    }
}
