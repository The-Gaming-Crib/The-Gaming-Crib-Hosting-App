package net.thegamingcrib.panel;

import android.net.Uri;
import android.webkit.JsPromptResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebView;

class Chrome extends WebChromeClient {
    MainActivity app;
    WebView web;
    int index;

    Chrome(MainActivity app, WebView web, int index) {
        this.index = index;
        this.app = app;
        this.web = web;
    }

    @Override
    public void onProgressChanged(WebView view, int progress) {
        if (app.webs[app.current] != web) return;
        app.bar.setProgress(progress);
        app.bar.setVisibility(progress < 100 ? 0 : 8);
    }

    @Override
    public boolean onJsPrompt(WebView view, String url, String message, String value, JsPromptResult result) {
        if (!"tgc".equals(message)) return false;
        if (app.onPanel(url, index) && app.auto(index)) app.remember(index, value);
        result.confirm("");
        return true;
    }

    @Override
    public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
        app.chooseFiles(callback);
        return true;
    }
}
