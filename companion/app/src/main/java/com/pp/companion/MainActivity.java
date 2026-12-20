package com.pp.companion;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.TextView;

public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        startService(new Intent(this, ServerService.class));
        TextView t = new TextView(this);
        t.setText("PP Companion: local login server running at 127.0.0.1:8088. You can open the game now.");
        t.setPadding(40, 40, 40, 40);
        setContentView(t);
    }
}
