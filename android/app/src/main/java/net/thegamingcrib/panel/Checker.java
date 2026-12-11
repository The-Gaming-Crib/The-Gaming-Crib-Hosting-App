package net.thegamingcrib.panel;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;

/** Runs off the main thread and reports which of the shown panels can't be reached. */
class Checker implements Runnable {
    MainActivity app;
    boolean[] which;

    Checker(MainActivity app, boolean[] which) {
        this.app = app;
        this.which = which;
    }

    boolean reachable(String address) {
        try {
            HttpURLConnection connection = (HttpURLConnection) new URL(address).openConnection();
            connection.setConnectTimeout(8000);
            connection.setReadTimeout(8000);
            int code = connection.getResponseCode();
            connection.disconnect();
            return code < 500;
        } catch (IOException e) {
            return false;
        }
    }

    @Override
    public void run() {
        String message = "";
        for (int i = 0; i < 2; i++) {
            if (which[i] && !reachable(app.urls[i])) {
                if (message.length() > 0) message = message.concat("\n");
                message = message.concat("⚠ ").concat(app.names[i]).concat(" is down or can't be reached");
            }
        }
        app.runOnUiThread(new Banner(app, message));
    }
}
