package com.nutriai.tracker.data.api;

import com.nutriai.tracker.data.model.ApiModels;

import okhttp3.MultipartBody;
import okhttp3.RequestBody;
import retrofit2.Call;
import retrofit2.http.Body;
import retrofit2.http.DELETE;
import retrofit2.http.GET;
import retrofit2.http.Multipart;
import retrofit2.http.PATCH;
import retrofit2.http.POST;
import retrofit2.http.PUT;
import retrofit2.http.Part;
import retrofit2.http.Path;
import retrofit2.http.Query;

public interface ApiService {

    // Авторизация
    @POST("auth/register")
    Call<ApiModels.TokenResponse> register(@Body ApiModels.RegisterRequest body);

    @POST("auth/login")
    Call<ApiModels.TokenResponse> login(@Body ApiModels.LoginRequest body);

    @POST("auth/refresh")
    Call<ApiModels.TokenResponse> refresh(@Body ApiModels.RefreshRequest body);

    @POST("auth/logout")
    Call<Void> logout();

    // Пользователь
    @GET("users/me")
    Call<ApiModels.UserMe> me();

    @GET("goals")
    Call<ApiModels.GoalsResponse> goals();

    // Профиль
    @GET("profile")
    Call<ApiModels.Profile> getProfile();

    @PUT("profile")
    Call<ApiModels.Profile> upsertProfile(@Body ApiModels.ProfileRequest body);

    @PATCH("profile")
    Call<ApiModels.Profile> patchProfile(@Body ApiModels.ProfileRequest body);

    @GET("profile/norm")
    Call<ApiModels.Norm> getNorm();

    // Дневные записи
    @GET("daily-entries")
    Call<ApiModels.DailyEntryListResponse> listEntries(
            @Query("date_from") String dateFrom,
            @Query("date_to") String dateTo
    );

    @GET("daily-entries/{date}")
    Call<ApiModels.DailyEntry> getEntry(@Path("date") String date);

    @PUT("daily-entries/{date}")
    Call<ApiModels.DailyEntry> upsertEntry(
            @Path("date") String date,
            @Body ApiModels.DailyEntryRequest body
    );

    @PATCH("daily-entries/{date}")
    Call<ApiModels.DailyEntry> patchEntry(
            @Path("date") String date,
            @Body ApiModels.DailyEntryRequest body
    );

    // Блюда
    @POST("daily-entries/{date}/meals")
    Call<ApiModels.Meal> createMeal(
            @Path("date") String date,
            @Body ApiModels.MealManualCreate body
    );

    @Multipart
    @POST("daily-entries/{date}/meals/photo")
    Call<ApiModels.MealPhotoAccepted> uploadMealPhoto(
            @Path("date") String date,
            @Part("meal_type") RequestBody mealType,
            @Part MultipartBody.Part photo
    );

    @GET("meals/{id}")
    Call<ApiModels.Meal> getMeal(@Path("id") String mealId);

    @PATCH("meals/{id}")
    Call<ApiModels.MealPatchResponse> patchMeal(
            @Path("id") String mealId,
            @Body ApiModels.MealPatch body
    );

    @DELETE("meals/{id}")
    Call<Void> deleteMeal(@Path("id") String mealId);

    // Рекомендации
    @POST("daily-entries/{date}/recommendations")
    Call<ApiModels.RecommendationAccepted> createRecommendation(@Path("date") String date);

    @GET("recommendations/{id}")
    Call<ApiModels.Recommendation> getRecommendation(@Path("id") String recommendationId);

    @GET("daily-entries/{date}/recommendations")
    Call<ApiModels.RecommendationListResponse> listRecommendations(@Path("date") String date);

    // Перекус
    @GET("snack/status")
    Call<ApiModels.SnackResponse> snackStatus();

    @POST("snack/requests")
    Call<ApiModels.SnackResponse> snackRequest(@Body ApiModels.SnackRequest body);

    // Статистика
    @GET("stats/calendar")
    Call<ApiModels.CalendarResponse> calendar(
            @Query("year") int year,
            @Query("month") int month
    );
}
