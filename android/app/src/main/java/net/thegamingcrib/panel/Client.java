package net.thegamingcrib.panel;

import android.net.Uri;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;

class Client extends WebViewClient {
    MainActivity app;
    int index;

    Client(MainActivity app, int index) {
        this.app = app;
        this.index = index;
    }

    @Override
    public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
        if (!request.isForMainFrame()) return false;
        Uri url = request.getUrl();
        // One-time download links must go straight to the downloader: opening them first uses them up.
        if (Downloads.isDirectLink(url)) {
            Downloads.save(app, url.toString(), view.getSettings().getUserAgentString(), Downloads.linkName(url));
            return true;
        }
        String host = url.getHost();
        if (app.hosts[0].equals(host) || app.hosts[1].equals(host)) return false;
        app.openOutside(url);
        return true;
    }

    @Override
    public void onPageFinished(WebView view, String url) {
        app.inject(view, index);
    }

    @Override
    public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
        if (!request.isForMainFrame()) return;
        String page = "<meta name='viewport' content='width=device-width'>"
                .concat("<body style='background:#12182B;color:#fff;font-family:sans-serif;text-align:center;padding-top:35vh'>")
                .concat("<p>Can't reach this panel.</p><a style='color:#4FB3D1;font-size:20px' href='")
                .concat(app.urls[index])
                .concat("'>Try again</a></body>");
        view.loadDataWithBaseURL(null, page, "text/html", "utf-8", null);
    }
}
