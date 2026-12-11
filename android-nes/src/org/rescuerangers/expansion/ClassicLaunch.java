package org.rescuerangers.expansion;

import android.app.Activity;
import android.content.Intent;

/** Called by Godot's JavaClassWrapper. Runs on the Android UI thread. */
public final class ClassicLaunch {
    private ClassicLaunch() {}
    public static void open(Activity host) {
        if (host == null || host.isFinishing()) return;
        MusicSession.stop();
        host.runOnUiThread(() -> host.startActivity(new Intent(host, MainActivity.class)));
    }
}
