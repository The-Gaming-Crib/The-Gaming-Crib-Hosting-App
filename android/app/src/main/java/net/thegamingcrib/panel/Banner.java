package net.thegamingcrib.panel;

class Banner implements Runnable {
    MainActivity app;
    String message;

    Banner(MainActivity app, String message) {
        this.app = app;
        this.message = message;
    }

    @Override
    public void run() {
        app.banner.setText(message);
        app.banner.setVisibility(message.length() > 0 ? 0 : 8);
    }
}
