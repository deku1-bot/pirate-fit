package com.gymlog.pirate;

import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        // app-local plugin: live rest countdown in the notification bar
        registerPlugin(RestTimerPlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        // the launch video starts by itself, with sound, instead of waiting for a tap on a play button
        getBridge().getWebView().getSettings().setMediaPlaybackRequiresUserGesture(false);
    }
}
