package net.thegamingcrib.panel;

import android.app.DownloadManager;
import android.net.Uri;
import android.os.Build;
import android.util.Base64;
import android.webkit.CookieManager;
import android.webkit.URLUtil;
import android.widget.Toast;
import org.json.JSONObject;

/** Saves files into the phone's Downloads folder. */
class Downloads {
    /** Signed links from the game server nodes (Wings) or from backup storage. */
    static boolean isDirectLink(Uri url) {
        String path = url.getPath();
        if (path == null) return false;
        if (url.getQueryParameter("X-Amz-Signature") != null) return true;
        return (path.endsWith("/download/file") || path.endsWith("/download/backup"))
                && url.getQueryParameter("token") != null;
    }

    /** The file name is inside the link's token. */
    static String linkName(Uri url) {
        try {
            String token = url.getQueryParameter("token");
            if (token != null) {
                String[] parts = token.split("\\.", 3);
                JSONObject claims = new JSONObject(new String(Base64.decode(parts[1], 11), "UTF-8"));
                String file = claims.optString("file_path");
                if (file.length() > 0) return file.substring(file.lastIndexOf("/") + 1);
                String backup = claims.optString("backup_uuid");
                if (backup.length() > 0) return "backup-".concat(backup).concat(".tar.gz");
            }
        } catch (Exception ignored) {
            // Fall through to the name in the address.
        }
        String last = url.getLastPathSegment();
        return last == null ? "download" : last;
    }

    static String nameFor(String url, String disposition, String type) {
        return URLUtil.guessFileName(url, disposition, type);
    }

    static void save(MainActivity app, String address, String agent, String name) {
        if (!address.startsWith("https://") && !address.startsWith("http://")) {
            Toast.makeText(app, "This file can't be downloaded in the app", 1).show();
            return;
        }
        // Android 9 and older ask before an app may write to Downloads.
        if (Build.VERSION.SDK_INT < 29
                && app.checkSelfPermission("android.permission.WRITE_EXTERNAL_STORAGE") != 0) {
            String[] wanted = new String[1];
            wanted[0] = "android.permission.WRITE_EXTERNAL_STORAGE";
            app.requestPermissions(wanted, 3);
            Toast.makeText(app, "Allow storage access, then download again", 1).show();
            return;
        }
        try {
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(address));
            String cookies = CookieManager.getInstance().getCookie(address);
            if (cookies != null) request.addRequestHeader("Cookie", cookies);
            request.addRequestHeader("User-Agent", agent);
            request.setTitle(name);
            request.setNotificationVisibility(1);
            request.setDestinationInExternalPublicDir("Download", name);
            DownloadManager manager = (DownloadManager) app.getSystemService("download");
            manager.enqueue(request);
            Toast.makeText(app, "Downloading to your Downloads folder", 0).show();
        } catch (Exception e) {
            Toast.makeText(app, "Download failed", 1).show();
        }
    }
}
