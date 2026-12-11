package org.rescuerangers.expansion;

import java.util.HashMap;

final class PhysicalInput {
    private static final int PORT_COUNT = 2;

    private static final class Device {
        final HashMap<Integer, Integer> keys = new HashMap<>();
        int axes;
    }

    private final HashMap<Integer, Integer> ports = new HashMap<>();
    private final Device[] devices = {new Device(), new Device()};

    private Device device(int id) {
        Integer port = ports.get(id);
        if (port != null) return devices[port];
        for (int candidate = 0; candidate < PORT_COUNT; candidate++) {
            if (!ports.containsValue(candidate)) {
                ports.put(id, candidate);
                return devices[candidate];
            }
        }
        return null;
    }

    void press(int deviceId, int key, int mask) {
        Device state = device(deviceId);
        if (state != null) state.keys.put(key, mask);
    }

    void release(int deviceId, int key) {
        Integer port = ports.get(deviceId);
        if (port != null) devices[port].keys.remove(key);
    }

    void axes(int deviceId, int mask) {
        if (mask == 0 && !ports.containsKey(deviceId)) return;
        Device state = device(deviceId);
        if (state != null) state.axes = mask;
    }

    void remove(int deviceId) {
        Integer port = ports.remove(deviceId);
        if (port != null) clear(devices[port]);
    }

    private void clear(Device state) {
        state.keys.clear();
        state.axes = 0;
    }

    void clear() {
        for (Device state : devices) clear(state);
    }

    int mask(int port) {
        Device state = devices[port];
        int mask = state.axes;
        for (int keyMask : state.keys.values()) mask |= keyMask;
        return mask;
    }
}
