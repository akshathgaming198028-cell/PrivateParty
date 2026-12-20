package com.pp.companion;

import android.app.Service;
import android.content.Intent;
import android.os.IBinder;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

public class ServerService extends Service {
    private static boolean started = false;

    @Override
    public void onCreate() {
        super.onCreate();
        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(this));
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (!started) {
            started = true;
            java.io.File dir = getExternalFilesDir(null);
            if (dir == null) dir = getFilesDir();
            Python.getInstance().getModule("server").callAttr("start", dir.getAbsolutePath());
        }
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
