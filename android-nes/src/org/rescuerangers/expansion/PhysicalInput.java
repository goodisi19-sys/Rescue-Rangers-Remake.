package org.rescuerangers.expansion;

import java.util.HashMap;

final class PhysicalInput {
    private static final class Device {
        final HashMap<Integer, Integer> keys = new HashMap<>();
        int axes;
    }

    private final HashMap<Integer, Device> devices = new HashMap<>();

    private Device device(int id) {
        Device state = devices.get(id);
        if (state == null) {
            state = new Device();
            devices.put(id, state);
        }
        return state;
    }

    void press(int deviceId, int key, int mask) {
        device(deviceId).keys.put(key, mask);
    }

    void release(int deviceId, int key) {
        Device state = devices.get(deviceId);
        if (state != null) state.keys.remove(key);
    }

    void axes(int deviceId, int mask) {
        device(deviceId).axes = mask;
    }

    void remove(int deviceId) {
        devices.remove(deviceId);
    }

    void clear() {
        devices.clear();
    }

    int mask() {
        int mask = 0;
        for (Device state : devices.values()) {
            mask |= state.axes;
            for (int keyMask : state.keys.values()) mask |= keyMask;
        }
        return mask;
    }
}
