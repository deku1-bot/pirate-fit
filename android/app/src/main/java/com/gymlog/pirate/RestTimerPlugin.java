package com.gymlog.pirate;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Live rest countdown in the notification bar while the app is in the background.
 * The notification's clock counts down to the end of the rest on its own (no app code runs meanwhile)
 * and the notification removes itself when the rest is over. The "rest over" alert with sound is
 * scheduled separately by the Local Notifications plugin.
 */
@CapacitorPlugin(name = "RestTimer")
public class RestTimerPlugin extends Plugin {

    private static final String CHANNEL = "rest_live";
    private static final int ID = 7301;

    @PluginMethod
    public void start(PluginCall call) {
        Long end = call.getLong("end");
        if (end == null) {
            call.reject("end is required");
            return;
        }
        long left = end - System.currentTimeMillis();
        Context ctx = getContext();
        NotificationManagerCompat nm = NotificationManagerCompat.from(ctx);
        if (left <= 0 || !nm.areNotificationsEnabled()) {
            nm.cancel(ID);
            call.resolve();
            return;
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(CHANNEL, "Rest countdown", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("Shows the time left in your rest while the app is in the background");
            ch.setShowBadge(false);
            ch.setSound(null, null);
            ch.enableVibration(false);
            ctx.getSystemService(NotificationManager.class).createNotificationChannel(ch);
        }
        Intent open = ctx.getPackageManager().getLaunchIntentForPackage(ctx.getPackageName());
        PendingIntent tap = open == null ? null
            : PendingIntent.getActivity(ctx, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        NotificationCompat.Builder b = new NotificationCompat.Builder(ctx, CHANNEL)
            .setSmallIcon(R.drawable.ic_stat_rest)
            .setContentTitle(call.getString("title", "Resting"))
            .setContentText(call.getString("body", ""))
            .setWhen(end)
            .setShowWhen(true)
            .setUsesChronometer(true)
            .setChronometerCountDown(true)
            .setTimeoutAfter(left)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .setCategory(NotificationCompat.CATEGORY_STOPWATCH)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC);
        if (tap != null) b.setContentIntent(tap);
        try {
            nm.notify(ID, b.build());
        } catch (SecurityException e) {
            // notification permission was withdrawn: nothing to show
        }
        call.resolve();
    }

    @PluginMethod
    public void stop(PluginCall call) {
        NotificationManagerCompat.from(getContext()).cancel(ID);
        call.resolve();
    }
}
