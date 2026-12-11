package com.nutriai.tracker.data.api;

import android.content.Context;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.nutriai.tracker.BuildConfig;
import com.nutriai.tracker.data.session.SessionManager;

import java.util.concurrent.TimeUnit;

import okhttp3.OkHttpClient;
import okhttp3.logging.HttpLoggingInterceptor;
import retrofit2.Retrofit;
import retrofit2.converter.gson.GsonConverterFactory;

public final class ApiClient {

    private static volatile ApiClient instance;

    private final ApiService service;

    private ApiClient(Context context) {
        Context appContext = context.getApplicationContext();
        SessionManager session = SessionManager.getInstance(appContext);

        Gson gson = new GsonBuilder().create();

        HttpLoggingInterceptor logging = new HttpLoggingInterceptor();
        logging.setLevel(BuildConfig.DEBUG
                ? HttpLoggingInterceptor.Level.BASIC
                : HttpLoggingInterceptor.Level.NONE);

        OkHttpClient plainClient = new OkHttpClient.Builder()
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(60, TimeUnit.SECONDS)
                .writeTimeout(60, TimeUnit.SECONDS)
                .build();

        Retrofit plainRetrofit = new Retrofit.Builder()
                .baseUrl(BuildConfig.API_BASE_URL)
                .client(plainClient)
                .addConverterFactory(GsonConverterFactory.create(gson))
                .build();
        ApiService refreshService = plainRetrofit.create(ApiService.class);

        OkHttpClient httpClient = plainClient.newBuilder()
                .addInterceptor(new AuthInterceptor(session))
                .authenticator(new TokenAuthenticator(session, refreshService))
                .addInterceptor(logging)
                .build();

        Retrofit retrofit = new Retrofit.Builder()
                .baseUrl(BuildConfig.API_BASE_URL)
                .client(httpClient)
                .addConverterFactory(GsonConverterFactory.create(gson))
                .build();

        service = retrofit.create(ApiService.class);
    }

    public static ApiClient get(Context context) {
        if (instance == null) {
            synchronized (ApiClient.class) {
                if (instance == null) {
                    instance = new ApiClient(context);
                }
            }
        }
        return instance;
    }

    public ApiService service() {
        return service;
    }

    public String absoluteMediaUrl(String path) {
        return UrlUtils.absoluteMediaUrl(BuildConfig.API_BASE_URL, path);
    }
}
