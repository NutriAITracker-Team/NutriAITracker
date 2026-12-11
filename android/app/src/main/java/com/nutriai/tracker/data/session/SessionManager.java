package com.nutriai.tracker.data.session;

import android.content.Context;
import android.content.SharedPreferences;

import com.nutriai.tracker.data.model.ApiModels;

public final class SessionManager {

    private static final String PREFS_NAME = "nutriai_session";
    private static final String KEY_ACCESS = "access_token";
    private static final String KEY_REFRESH = "refresh_token";
    private static final String KEY_EMAIL = "email";

    private static volatile SessionManager instance;

    private final SharedPreferences prefs;

    private SessionManager(Context context) {
        prefs = context.getApplicationContext()
                .getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
    }

    public static SessionManager getInstance(Context context) {
        if (instance == null) {
            synchronized (SessionManager.class) {
                if (instance == null) {
                    instance = new SessionManager(context);
                }
            }
        }
        return instance;
    }

    public synchronized void saveSession(ApiModels.TokenResponse response) {
        SharedPreferences.Editor editor = prefs.edit()
                .putString(KEY_ACCESS, response.accessToken)
                .putString(KEY_REFRESH, response.refreshToken);
        // /auth/refresh не возвращает user — email при этом не затираем.
        if (response.user != null && response.user.email != null) {
            editor.putString(KEY_EMAIL, response.user.email);
        }
        editor.apply();
    }

    public String getAccessToken() {
        return prefs.getString(KEY_ACCESS, null);
    }

    public String getRefreshToken() {
        return prefs.getString(KEY_REFRESH, null);
    }

    public String getEmail() {
        return prefs.getString(KEY_EMAIL, null);
    }

    public boolean isLoggedIn() {
        String access = getAccessToken();
        return access != null && !access.isEmpty();
    }

    public synchronized void clear() {
        prefs.edit().clear().apply();
    }
}
