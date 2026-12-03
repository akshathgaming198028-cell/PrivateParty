package com.dts.freefire.srv;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.util.Log;
import java.lang.reflect.Method;

/**
 * Starts the embedded Python server (Chaquopy) when the app launches.
 * Android creates every declared ContentProvider at app start, before any game code runs.
 * The manifest entry for com.facebook.FacebookContentProvider is renamed to this class (same length).
 * Chaquopy is called through reflection so this only needs android.jar to compile.
 */
public class SrvBootProvider extends ContentProvider {
    @Override
    public boolean onCreate() {
        try {
            Context ctx = getContext();
            Class<?> platformCls = Class.forName("com.chaquo.python.Python$Platform");
            Class<?> androidPlatform = Class.forName("com.chaquo.python.android.AndroidPlatform");
            Object platform = androidPlatform.getConstructor(Context.class).newInstance(ctx);
            Class<?> pyCls = Class.forName("com.chaquo.python.Python");
            Method start = pyCls.getMethod("start", platformCls);
            start.invoke(null, platform);
            Object py = pyCls.getMethod("getInstance").invoke(null);
            Object mod = py.getClass().getMethod("getModule", String.class).invoke(py, "alpha_srv");
            String dir = ctx.getFilesDir().getAbsolutePath();
            mod.getClass().getMethod("callAttr", String.class, Object[].class)
                .invoke(mod, "start", new Object[] { dir });
            Log.i("ALPHA_SRV", "server started");
        } catch (Throwable t) {
            Log.e("ALPHA_SRV", "start failed", t);
        }
        return true;
    }

    @Override public Cursor query(Uri uri, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri uri) { return null; }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String s, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String s, String[] a) { return 0; }
}
