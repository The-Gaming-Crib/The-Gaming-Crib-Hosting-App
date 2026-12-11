package net.thegamingcrib.panel;

import android.annotation.TargetApi;
import android.hardware.biometrics.BiometricPrompt;

@TargetApi(28)
class AuthResult extends BiometricPrompt.AuthenticationCallback {
    MainActivity app;

    AuthResult(MainActivity app) {
        this.app = app;
    }

    @Override
    public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
        app.unlock();
    }

    @Override
    public void onAuthenticationError(int code, CharSequence message) {
        app.prompting = false;
    }
}
