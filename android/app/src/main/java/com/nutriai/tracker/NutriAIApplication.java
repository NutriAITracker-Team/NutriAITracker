package com.nutriai.tracker;

import android.app.Application;

import com.nutriai.tracker.data.api.ApiClient;

public class NutriAIApplication extends Application {

    @Override
    public void onCreate() {
        super.onCreate();
        // Прогреваем синглтон, чтобы Retrofit создался один раз.
        ApiClient.get(this);
    }
}
