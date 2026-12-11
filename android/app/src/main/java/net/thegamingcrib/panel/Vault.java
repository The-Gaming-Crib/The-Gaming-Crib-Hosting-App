package net.thegamingcrib.panel;

import android.security.keystore.KeyGenParameterSpec;
import android.util.Base64;
import java.security.Key;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.spec.GCMParameterSpec;

/** Encrypts saved logins with a key held in the Android Keystore. */
class Vault {
    static Key key() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        Key existing = store.getKey("tgc-login", null);
        if (existing != null) return existing;
        KeyGenerator generator = KeyGenerator.getInstance("AES", "AndroidKeyStore");
        KeyGenParameterSpec.Builder spec = new KeyGenParameterSpec.Builder("tgc-login", 3);
        String[] mode = new String[1];
        mode[0] = "GCM";
        String[] padding = new String[1];
        padding[0] = "NoPadding";
        spec.setBlockModes(mode);
        spec.setEncryptionPaddings(padding);
        generator.init(spec.build());
        return generator.generateKey();
    }

    static String seal(String text) {
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(1, key());
            byte[] sealed = cipher.doFinal(text.getBytes("UTF-8"));
            return Base64.encodeToString(cipher.getIV(), 2).concat(":").concat(Base64.encodeToString(sealed, 2));
        } catch (Exception e) {
            return null;
        }
    }

    static String open(String stored) {
        if (stored == null) return "";
        try {
            int split = stored.indexOf(":");
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(2, key(), new GCMParameterSpec(128, Base64.decode(stored.substring(0, split), 2)));
            return new String(cipher.doFinal(Base64.decode(stored.substring(split + 1), 2)), "UTF-8");
        } catch (Exception e) {
            return "";
        }
    }
}
