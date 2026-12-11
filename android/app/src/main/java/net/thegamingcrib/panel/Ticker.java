package net.thegamingcrib.panel;

/** Re-checks the panels every minute while the app is open. */
class Ticker implements Runnable {
    MainActivity app;

    Ticker(MainActivity app) {
        this.app = app;
    }

    @Override
    public void run() {
        app.check();
        app.handler.postDelayed(this, 60000L);
    }
}
