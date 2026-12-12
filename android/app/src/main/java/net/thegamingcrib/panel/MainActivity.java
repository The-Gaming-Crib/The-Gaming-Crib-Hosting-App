package net.thegamingcrib.panel;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.SharedPreferences;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Handler;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;

public class MainActivity extends Activity implements View.OnClickListener, DownloadListener {
    static final int PICK_FILES = 1, UNLOCK = 2;
    static final int BACKGROUND = 0xFF12182B, ACCENT = 0xFF4FB3D1, WHITE = 0xFFFFFFFF, RED = 0xFFB91C1C;

    String[] names, urls, hosts;
    SharedPreferences prefs;
    Handler handler;
    Ticker ticker;

    LinearLayout main;
    TextView banner;
    ProgressBar bar;
    FrameLayout pages;
    WebView[] webs;
    Button[] tabs;
    Button settingsButton, saveButton, unlockButton;
    EditText nameField;
    CheckBox[] picks;
    CheckBox lockBox;

    Button[] loginButtons;
    Button loginSave, loginForget, loginBack, closeButton;
    CheckBox autoBox;
    EditText userInput, passInput;
    int editing;
    boolean[] userSent, passSent;

    ValueCallback<Uri[]> files;
    int current;
    boolean unlocked, prompting, picking, inSettings, inLogin;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        names = new String[2];
        names[0] = "Game servers";
        names[1] = "Web hosting";
        urls = new String[2];
        urls[0] = "https://panel.thegamingcrib.net";
        urls[1] = "https://hestia.thegamingcrib.net";
        hosts = new String[2];
        hosts[0] = "panel.thegamingcrib.net";
        hosts[1] = "hestia.thegamingcrib.net";
        webs = new WebView[2];
        tabs = new Button[2];
        picks = new CheckBox[2];
        loginButtons = new Button[2];
        userSent = new boolean[2];
        passSent = new boolean[2];
        prefs = getSharedPreferences("settings", 0);
        handler = new Handler();
        ticker = new Ticker(this);
        setTitle(appName());
        buildMain();
        if (!prefs.getBoolean("setup", false)) showSettings();
        else if (!prefs.getBoolean("lock", false)) showMain();
    }

    String appName() {
        String value = prefs.getString("appName", "");
        if (value == null || value.trim().length() == 0) return "The Gaming Crib Hosting";
        return value.trim();
    }

    boolean shown(int i) {
        return prefs.getBoolean(i == 0 ? "panel0" : "panel1", true);
    }

    int px(int dp) {
        return dp * getResources().getDisplayMetrics().densityDpi / 160;
    }

    TextView text(String value, int color) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextColor(color);
        view.setPadding(px(12), px(10), px(12), px(10));
        return view;
    }

    Button button(String label) {
        Button button = new Button(this);
        button.setText(label);
        button.setAllCaps(false);
        button.setOnClickListener(this);
        return button;
    }

    void buildMain() {
        main = new LinearLayout(this);
        main.setOrientation(1);
        main.setBackgroundColor(BACKGROUND);
        main.setFitsSystemWindows(true);

        banner = text("", WHITE);
        banner.setBackgroundColor(RED);
        banner.setVisibility(8);
        main.addView(banner, new LinearLayout.LayoutParams(-1, -2));

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100);
        bar.setVisibility(8);
        main.addView(bar, new LinearLayout.LayoutParams(-1, px(6)));

        pages = new FrameLayout(this);
        main.addView(pages, new LinearLayout.LayoutParams(-1, 0, 1.0f));

        LinearLayout bottom = new LinearLayout(this);
        for (int i = 0; i < 2; i++) {
            tabs[i] = button(names[i]);
            bottom.addView(tabs[i], new LinearLayout.LayoutParams(0, -2, 1.0f));
        }
        settingsButton = button("⚙ Settings");
        bottom.addView(settingsButton, new LinearLayout.LayoutParams(0, -2, 1.0f));
        main.addView(bottom, new LinearLayout.LayoutParams(-1, -2));
    }

    void showMain() {
        inSettings = false;
        inLogin = false;
        setContentView(main);
        boolean both = shown(0) && shown(1);
        for (int i = 0; i < 2; i++) tabs[i].setVisibility(both ? 0 : 8);
        if (!shown(current)) current = 1 - current;
        select(current);
        check();
    }

    void select(int index) {
        current = index;
        if (webs[index] == null) createWeb(index);
        for (int i = 0; i < 2; i++) {
            if (webs[i] != null) webs[i].setVisibility(i == index ? 0 : 8);
            tabs[i].setTextColor(i == index ? ACCENT : WHITE);
            tabs[i].setBackgroundColor(BACKGROUND);
        }
        settingsButton.setTextColor(WHITE);
        settingsButton.setBackgroundColor(BACKGROUND);
        bar.setVisibility(8);
    }

    void createWeb(int index) {
        WebView web = new WebView(this);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        web.setWebViewClient(new Client(this, index));
        web.setWebChromeClient(new Chrome(this, web, index));
        web.setDownloadListener(this);
        webs[index] = web;
        pages.addView(web);
        web.loadUrl(urls[index]);
    }

    void showSettings() {
        inSettings = true;
        inLogin = false;
        LinearLayout list = column();
        if (prefs.getBoolean("setup", false)) {
            closeButton = button("\u2715 Close");
            list.addView(closeButton);
        }
        list.addView(text("App name", ACCENT));
        nameField = input("The Gaming Crib Hosting", 1);
        nameField.setText(prefs.getString("appName", ""));
        list.addView(nameField);
        list.addView(text("Which panels do you want to show?", WHITE));
        for (int i = 0; i < 2; i++) {
            CheckBox box = new CheckBox(this);
            box.setText(names[i]);
            box.setTextColor(WHITE);
            box.setChecked(shown(i));
            picks[i] = box;
            list.addView(box);
        }
        list.addView(text("Security", ACCENT));
        lockBox = new CheckBox(this);
        lockBox.setText("Lock the app (fingerprint, face or PIN)");
        lockBox.setTextColor(WHITE);
        lockBox.setChecked(prefs.getBoolean("lock", false));
        list.addView(lockBox);
        saveButton = button("Save");
        list.addView(saveButton);
        if (prefs.getBoolean("setup", false)) {
            list.addView(text("Saved logins", ACCENT));
            for (int i = 0; i < 2; i++) {
                loginButtons[i] = button("Auto login: ".concat(names[i]));
                list.addView(loginButtons[i]);
            }
        }
        show(list);
    }

    LinearLayout column() {
        LinearLayout list = new LinearLayout(this);
        list.setOrientation(1);
        list.setPadding(px(20), px(20), px(20), px(20));
        return list;
    }

    /** Shows a scrolling form, kept to a readable width in the middle of tablets. */
    void show(LinearLayout list) {
        int width = getResources().getDisplayMetrics().widthPixels;
        int height = getResources().getDisplayMetrics().heightPixels;
        if (height < width) width = height;
        if (px(480) < width) width = px(480);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BACKGROUND);
        scroll.setFitsSystemWindows(true);
        scroll.addView(list, new FrameLayout.LayoutParams(width, -2, 1));
        setContentView(scroll);
    }

    EditText input(String hint, int type) {
        EditText field = new EditText(this);
        field.setInputType(type);
        field.setHint(hint);
        field.setTextColor(WHITE);
        field.setHintTextColor(0xFF8B93A7);
        return field;
    }

    void showLogin(int index) {
        editing = index;
        inSettings = false;
        inLogin = true;
        String name = Vault.open(prefs.getString(key("user", index), null));
        boolean saved = Vault.open(prefs.getString(key("pass", index), null)).length() > 0;
        LinearLayout list = column();
        list.addView(text("Auto login: ".concat(names[index]), ACCENT));
        autoBox = new CheckBox(this);
        autoBox.setText("Log me in automatically");
        autoBox.setTextColor(WHITE);
        autoBox.setChecked(auto(index));
        list.addView(autoBox);
        userInput = input("Username or email", 0x80001);
        userInput.setText(name);
        list.addView(userInput);
        passInput = input(saved ? "Password saved (type to change it)" : "Password", 0x81);
        list.addView(passInput);
        loginSave = button("Save login");
        list.addView(loginSave);
        loginForget = button("Forget saved login");
        list.addView(loginForget);
        loginBack = button("Back");
        list.addView(loginBack);
        show(list);
    }

    String key(String what, int index) {
        return what.concat(index == 0 ? "0" : "1");
    }

    boolean auto(int index) {
        return prefs.getBoolean(key("auto", index), true);
    }

    void saveLogin() {
        SharedPreferences.Editor editor = prefs.edit();
        editor.putBoolean(key("auto", editing), autoBox.isChecked());
        editor.putString(key("user", editing), Vault.seal(String.valueOf(userInput.getText())));
        String secret = String.valueOf(passInput.getText());
        if (secret.length() > 0) editor.putString(key("pass", editing), Vault.seal(secret));
        editor.apply();
        reload(editing);
        Toast.makeText(this, "Login saved", 0).show();
        showSettings();
    }

    void forgetLogin() {
        SharedPreferences.Editor editor = prefs.edit();
        editor.remove(key("user", editing));
        editor.remove(key("pass", editing));
        editor.apply();
        reload(editing);
        Toast.makeText(this, "Saved login removed", 0).show();
        showSettings();
    }

    /** Drops a panel's page so it is loaded fresh with the new login settings. */
    void reload(int index) {
        userSent[index] = false;
        passSent[index] = false;
        if (webs[index] == null) return;
        pages.removeView(webs[index]);
        webs[index].destroy();
        webs[index] = null;
    }

    /** True only for pages served by this panel over https. */
    boolean onPanel(String url, int index) {
        return url != null && url.startsWith(urls[index].concat("/"));
    }

    void inject(WebView web, int index) {
        if (!auto(index) || !onPanel(web.getUrl(), index)) return;
        String name = Vault.open(prefs.getString(key("user", index), null));
        String secret = Vault.open(prefs.getString(key("pass", index), null));
        String options = "({path:".concat(JSONObject.quote(index == 0 ? "/auth/login" : "/login"))
                .concat(",name:").concat(JSONObject.quote(name))
                .concat(",secret:").concat(JSONObject.quote(secret))
                .concat(",user:").concat(userSent[index] ? "false" : "true")
                .concat(",pass:").concat(passSent[index] ? "false" : "true")
                .concat("})");
        web.evaluateJavascript(Script.LOGIN.concat(options), null);
    }

    /** Messages from the login script: "sent\nstep", "user\nname" or "save\nname\npassword". */
    void remember(int index, String message) {
        String[] parts = message.split("\n", 3);
        if (parts.length < 2) return;
        if (parts[0].equals("sent")) {
            if (parts[1].equals("user")) userSent[index] = true;
            else passSent[index] = true;
            return;
        }
        SharedPreferences.Editor editor = prefs.edit();
        if (parts[1].length() > 0) editor.putString(key("user", index), Vault.seal(parts[1]));
        if (parts[0].equals("save") && parts.length == 3) {
            editor.putString(key("pass", index), Vault.seal(parts[2]));
        }
        editor.apply();
    }

    void save() {
        boolean first = picks[0].isChecked();
        boolean second = picks[1].isChecked();
        if (!first && !second) {
            Toast.makeText(this, "Choose at least one panel", 1).show();
            return;
        }
        boolean lock = lockBox.isChecked();
        if (lock) {
            KeyguardManager keyguard = (KeyguardManager) getSystemService("keyguard");
            if (!keyguard.isDeviceSecure()) {
                lockBox.setChecked(false);
                Toast.makeText(this, "Set a screen lock on your phone first", 1).show();
                return;
            }
        }
        SharedPreferences.Editor editor = prefs.edit();
        editor.putBoolean("panel0", first);
        editor.putBoolean("panel1", second);
        editor.putBoolean("lock", lock);
        editor.putBoolean("setup", true);
        editor.putString("appName", nameField.getText().toString().trim());
        editor.apply();
        setTitle(appName());
        unlocked = true;
        showMain();
    }

    void showLock() {
        inSettings = false;
        inLogin = false;
        LinearLayout list = new LinearLayout(this);
        list.setOrientation(1);
        list.setGravity(17);
        list.setBackgroundColor(BACKGROUND);
        list.addView(text(appName() + " is locked", WHITE));
        unlockButton = button("Unlock");
        list.addView(unlockButton);
        setContentView(list);
        authenticate();
    }

    void authenticate() {
        if (prompting) return;
        KeyguardManager keyguard = (KeyguardManager) getSystemService("keyguard");
        if (!keyguard.isDeviceSecure()) {
            unlock();
            return;
        }
        prompting = true;
        if (Build.VERSION.SDK_INT >= 30) {
            BiometricPrompt.Builder builder = new BiometricPrompt.Builder(this);
            builder.setTitle("Unlock " + appName());
            builder.setAllowedAuthenticators(0x80FF);
            builder.build().authenticate(new CancellationSignal(), getMainExecutor(), new AuthResult(this));
        } else {
            Intent intent = keyguard.createConfirmDeviceCredentialIntent("Unlock " + appName(), null);
            startActivityForResult(intent, UNLOCK);
        }
    }

    void unlock() {
        prompting = false;
        unlocked = true;
        showMain();
    }

    @Override
    public void onClick(View view) {
        if (view == saveButton) save();
        else if (view == unlockButton) authenticate();
        else if (view == settingsButton) showSettings();
        else if (view == tabs[0]) select(0);
        else if (view == tabs[1]) select(1);
        else if (view == loginButtons[0]) showLogin(0);
        else if (view == loginButtons[1]) showLogin(1);
        else if (view == loginSave) saveLogin();
        else if (view == loginForget) forgetLogin();
        else if (view == loginBack) showSettings();
        else if (view == closeButton) showMain();
    }

    void check() {
        if (!prefs.getBoolean("setup", false)) return;
        boolean[] which = new boolean[2];
        which[0] = shown(0);
        which[1] = shown(1);
        new Thread(new Checker(this, which)).start();
    }

    @Override
    protected void onStart() {
        super.onStart();
        if (prefs.getBoolean("setup", false) && prefs.getBoolean("lock", false) && !unlocked) showLock();
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (!prompting && !picking && prefs.getBoolean("lock", false)) unlocked = false;
    }

    @Override
    protected void onResume() {
        super.onResume();
        handler.removeCallbacks(ticker);
        handler.post(ticker);
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacks(ticker);
        CookieManager.getInstance().flush();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        boolean locked = prefs.getBoolean("lock", false) && !unlocked;
        if (!locked && inLogin) showSettings();
        else if (!locked && inSettings && prefs.getBoolean("setup", false)) showMain();
        else if (!locked && !inSettings && webs[current] != null && webs[current].canGoBack()) webs[current].goBack();
        else super.onBackPressed();
    }

    void openOutside(Uri url) {
        try {
            startActivity(new Intent("android.intent.action.VIEW", url));
        } catch (ActivityNotFoundException ignored) {
            Toast.makeText(this, "No app can open that link", 1).show();
        }
    }

    @Override
    public void onDownloadStart(String url, String agent, String disposition, String type, long length) {
        Downloads.save(this, url, agent, Downloads.nameFor(url, disposition, type));
    }

    void chooseFiles(ValueCallback<Uri[]> callback) {
        if (files != null) files.onReceiveValue(null);
        files = callback;
        picking = true;
        Intent pick = new Intent("android.intent.action.GET_CONTENT");
        pick.addCategory("android.intent.category.OPENABLE");
        pick.setType("*/*");
        pick.putExtra("android.intent.extra.ALLOW_MULTIPLE", true);
        startActivityForResult(pick, PICK_FILES);
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        if (request == UNLOCK) {
            prompting = false;
            if (result == -1) unlock();
            return;
        }
        picking = false;
        if (files == null) return;
        Uri[] picked = null;
        if (result == -1 && data != null) {
            ClipData clip = data.getClipData();
            if (clip != null) {
                int count = clip.getItemCount();
                picked = new Uri[count];
                for (int i = 0; i < count; i++) picked[i] = clip.getItemAt(i).getUri();
            } else if (data.getData() != null) {
                picked = new Uri[1];
                picked[0] = data.getData();
            }
        }
        files.onReceiveValue(picked);
        files = null;
    }
}
