"""Writes just enough of the Android API surface into the given folder for javac to compile against."""
import sys
from pathlib import Path
root = Path(sys.argv[1])
S = {}
def cls(name, body="", kind="class", ext=""): S[name] = (kind, ext, body)
def m(sig): return "public native " + sig + ";"
def i(sig): return sig + ";"
def w(*x): return "\n".join(x)
cls("android.annotation.TargetApi", "int value();", "@interface")
cls("android.R", "public static final class attr { public static final int progressBarStyleHorizontal = 0x01010078; }")
cls("android.content.Context", w(m("android.content.SharedPreferences getSharedPreferences(String n, int mode)"), m("android.content.res.Resources getResources()"),
    m("Object getSystemService(String n)"), m("int checkSelfPermission(String p)"), m("java.util.concurrent.Executor getMainExecutor()"), m("void startActivity(android.content.Intent i)")))
cls("android.app.Activity", w("protected native void onCreate(android.os.Bundle b);", "protected native void onStart();", "protected native void onStop();",
    "protected native void onResume();", "protected native void onPause();", m("void onBackPressed()"),
    "protected native void onActivityResult(int a, int b, android.content.Intent d);", m("void startActivityForResult(android.content.Intent i, int c)"),
    m("void setContentView(android.view.View v)"), m("void setTitle(CharSequence t)"), m("void requestPermissions(String[] p, int c)"), m("void runOnUiThread(Runnable r)")), ext="android.content.Context")
cls("android.app.KeyguardManager", w(m("boolean isDeviceSecure()"), m("android.content.Intent createConfirmDeviceCredentialIntent(CharSequence t, CharSequence d)")))
cls("android.content.ActivityNotFoundException", "", ext="RuntimeException")
cls("android.content.ClipData", w(m("int getItemCount()"), m("Item getItemAt(int i)"), "public static class Item { public native android.net.Uri getUri(); }"))
cls("android.content.Intent", w("public Intent(String a) {}", "public Intent(String a, android.net.Uri u) {}", m("Intent addCategory(String c)"), m("Intent setType(String t)"),
    m("Intent putExtra(String k, boolean v)"), m("android.content.ClipData getClipData()"), m("android.net.Uri getData()")))
cls("android.content.SharedPreferences", w(i("boolean getBoolean(String k, boolean d)"), i("String getString(String k, String d)"), i("Editor edit()"),
    "public interface Editor { Editor putBoolean(String k, boolean v); Editor putString(String k, String v); Editor remove(String k); void apply(); }"), "interface")
cls("android.content.res.Resources", m("android.util.DisplayMetrics getDisplayMetrics()"))
cls("android.util.DisplayMetrics", "public int densityDpi; public int widthPixels; public int heightPixels;")
cls("android.util.AttributeSet", "", "interface")
cls("android.net.Uri", w("public static native Uri parse(String s);", m("String getHost()"), m("String getPath()"), m("String getQueryParameter(String k)"), m("String getLastPathSegment()"), m("String toString()")))
cls("android.os.Bundle")
cls("android.os.Build", "public static class VERSION { public static int SDK_INT; }")
cls("android.os.CancellationSignal")
cls("android.os.Handler", w(m("boolean post(Runnable r)"), m("boolean postDelayed(Runnable r, long ms)"), m("void removeCallbacks(Runnable r)")))
cls("android.hardware.biometrics.BiometricPrompt", w(m("void authenticate(android.os.CancellationSignal c, java.util.concurrent.Executor e, AuthenticationCallback cb)"),
    "public static class Builder { public Builder(android.content.Context c) {} public native Builder setTitle(CharSequence t); public native Builder setAllowedAuthenticators(int a); public native android.hardware.biometrics.BiometricPrompt build(); }",
    "public static class AuthenticationResult {}",
    "public static abstract class AuthenticationCallback { public void onAuthenticationSucceeded(AuthenticationResult r) {} public void onAuthenticationError(int c, CharSequence m) {} }"))
cls("android.view.View", w("public View() {}", m("void setVisibility(int v)"), m("void setBackgroundColor(int c)"), m("void setPadding(int a, int b, int c, int d)"),
    m("void setFitsSystemWindows(boolean f)"), m("void setOnClickListener(OnClickListener l)"), "public interface OnClickListener { void onClick(View v); }"))
cls("android.view.ViewGroup", w(m("void addView(android.view.View v)"), m("void addView(android.view.View v, LayoutParams p)"), m("void removeView(android.view.View v)"), "public static class LayoutParams {}"), ext="android.view.View")
V = "public %s(android.content.Context c) {}"
cls("android.widget.FrameLayout", w("public FrameLayout() {}", V % "FrameLayout", "public static class LayoutParams extends android.view.ViewGroup.LayoutParams { public LayoutParams(int w, int h, int g) {} }"), ext="android.view.ViewGroup")
cls("android.widget.ScrollView", V % "ScrollView", ext="android.widget.FrameLayout")
cls("android.widget.LinearLayout", w(V % "LinearLayout", m("void setOrientation(int o)"), m("void setGravity(int g)"),
    "public static class LayoutParams extends android.view.ViewGroup.LayoutParams { public LayoutParams(int w, int h) {} public LayoutParams(int w, int h, float wt) {} }"), ext="android.view.ViewGroup")
cls("android.widget.TextView", w("public TextView() {}", V % "TextView", m("void setText(CharSequence t)"), m("void setTextColor(int c)"), m("void setAllCaps(boolean a)"), m("void setHint(CharSequence t)"), m("void setHintTextColor(int c)"), m("void setInputType(int t)")), ext="android.view.View")
cls("android.widget.Button", w("public Button() {}", V % "Button"), ext="android.widget.TextView")
cls("android.widget.CompoundButton", w("public CompoundButton() {}", m("void setChecked(boolean c)"), m("boolean isChecked()")), ext="android.widget.Button")
cls("android.widget.CheckBox", V % "CheckBox", ext="android.widget.CompoundButton")
cls("android.widget.ProgressBar", w("public ProgressBar(android.content.Context c, android.util.AttributeSet a, int s) {}", m("void setMax(int v)"), m("void setProgress(int v)")), ext="android.view.View")
cls("android.widget.Toast", w("public static native Toast makeText(android.content.Context c, CharSequence t, int d);", m("void show()")))
cls("android.webkit.CookieManager", w("public static native CookieManager getInstance();", m("void flush()"), m("String getCookie(String u)")))
cls("android.webkit.DownloadListener", i("void onDownloadStart(String u, String a, String d, String t, long l)"), "interface")
cls("android.webkit.ValueCallback<T>", i("void onReceiveValue(T v)"), "interface")
cls("android.webkit.WebSettings", w(m("void setJavaScriptEnabled(boolean b)"), m("void setDomStorageEnabled(boolean b)"), m("void setAllowFileAccess(boolean b)"), m("String getUserAgentString()")))
cls("android.webkit.WebView", w(V % "WebView", m("WebSettings getSettings()"), m("void setWebViewClient(WebViewClient c)"), m("void setWebChromeClient(WebChromeClient c)"),
    m("void setDownloadListener(DownloadListener l)"), m("void loadUrl(String u)"), m("boolean canGoBack()"), m("void goBack()"),
    m("void destroy()"), m("String getUrl()"), m("void evaluateJavascript(String s, ValueCallback<String> c)"), m("void loadDataWithBaseURL(String a, String b, String c, String d, String e)")), ext="android.view.ViewGroup")
cls("android.webkit.WebViewClient", w("public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return false; }",
    "public void onPageFinished(WebView v, String u) {}", "public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {}"))
cls("android.webkit.JsPromptResult", m("void confirm(String s)"))
cls("android.webkit.WebChromeClient", w("public void onProgressChanged(WebView v, int p) {}",
    "public boolean onJsPrompt(WebView v, String u, String m, String d, JsPromptResult r) { return false; }",
    "public boolean onShowFileChooser(WebView v, ValueCallback<android.net.Uri[]> c, FileChooserParams p) { return false; }", "public static abstract class FileChooserParams {}"))
cls("android.webkit.WebResourceRequest", w(i("boolean isForMainFrame()"), i("android.net.Uri getUrl()")), "interface")
cls("android.webkit.WebResourceError")
cls("android.widget.EditText", w(V % "EditText", m("android.text.Editable getText()")), ext="android.widget.TextView")
cls("android.text.Editable", "", "interface", "CharSequence")
cls("android.util.Base64", w("public static native String encodeToString(byte[] b, int f);", "public static native byte[] decode(String s, int f);"))
cls("org.json.JSONObject", w("public static native String quote(String s);", "public JSONObject(String s) throws Exception {}", m("String optString(String k)")))
cls("android.webkit.URLUtil", "public static native String guessFileName(String u, String d, String t);")
cls("android.app.DownloadManager", w(m("long enqueue(Request r)"), "public static class Request { public Request(android.net.Uri u) {} public native Request addRequestHeader(String k, String v); public native Request setTitle(CharSequence t); public native Request setNotificationVisibility(int v); public native Request setDestinationInExternalPublicDir(String d, String n); }"))
cls("android.security.keystore.KeyGenParameterSpec", "public static class Builder { public Builder(String a, int p) {} public native Builder setBlockModes(String... m); public native Builder setEncryptionPaddings(String... p); public native KeyGenParameterSpec build(); }",
    ext="Object implements java.security.spec.AlgorithmParameterSpec")
for name, (kind, ext, body) in S.items():
    base = name.split("<")[0]; pkg, simple = base.rsplit(".", 1); generic = name[len(base):]
    p = root / (base.replace(".", "/") + ".java"); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"package {pkg};\npublic {kind} {simple}{generic}{' extends ' + ext if ext else ''} {{\n{body}\n}}\n")
