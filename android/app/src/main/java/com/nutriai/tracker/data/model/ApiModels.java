package com.nutriai.tracker.data.model;

import com.google.gson.annotations.SerializedName;

import java.util.List;

/**
 * Модели ответов backend.
 *
 * Gson сопоставляет поля Java с JSON по имени. Для snake_case
 * используется @SerializedName.
 */
public final class ApiModels {

    private ApiModels() {
    }

    // ------------------------------------------------------------
    // Авторизация и пользователь
    // ------------------------------------------------------------

    public static class LoginRequest {
        public String email;
        public String password;

        public LoginRequest(String email, String password) {
            this.email = email;
            this.password = password;
        }
    }

    public static class RegisterRequest {
        public String email;
        public String password;
        @SerializedName("password_confirm")
        public String passwordConfirm;

        public RegisterRequest(String email, String password, String passwordConfirm) {
            this.email = email;
            this.password = password;
            this.passwordConfirm = passwordConfirm;
        }
    }

    public static class RefreshRequest {
        @SerializedName("refresh_token")
        public String refreshToken;

        public RefreshRequest(String refreshToken) {
            this.refreshToken = refreshToken;
        }
    }

    public static class TokenResponse {
        @SerializedName("access_token")
        public String accessToken;
        @SerializedName("refresh_token")
        public String refreshToken;
        @SerializedName("token_type")
        public String tokenType;
        @SerializedName("expires_in")
        public int expiresIn;
        public UserShort user;
    }

    public static class UserShort {
        public String id;
        public String email;
        public String role;
        @SerializedName("created_at")
        public String createdAt;
    }

    public static class UserMe {
        public String id;
        public String email;
        public String role;
        @SerializedName("is_active")
        public boolean isActive;
        @SerializedName("created_at")
        public String createdAt;
        @SerializedName("last_login_at")
        public String lastLoginAt;
        @SerializedName("profile_complete")
        public boolean profileComplete;
    }

    // ------------------------------------------------------------
    // Цели, профиль, норма
    // ------------------------------------------------------------

    public static class Goal {
        public int id;
        public String code;
        @SerializedName("title_ru")
        public String titleRu;
        public String description;
        @SerializedName("calorie_delta_pct")
        public Double calorieDeltaPct;
        public GoalMacros macros;
    }

    public static class GoalMacros {
        @SerializedName("protein_pct")
        public Double proteinPct;
        @SerializedName("fat_pct")
        public Double fatPct;
        @SerializedName("carb_pct")
        public Double carbPct;
    }

    public static class GoalsResponse {
        public List<Goal> items;
    }

    public static class Profile {
        @SerializedName("user_id")
        public String userId;
        public Integer age;
        @SerializedName("height_cm")
        public Double heightCm;
        @SerializedName("weight_kg")
        public Double weightKg;
        public String sex;
        public String lifestyle;
        public Goal goal;
        @SerializedName("target_weight_kg")
        public Double targetWeightKg;
        @SerializedName("daily_norm")
        public Norm dailyNorm;
        @SerializedName("is_complete")
        public boolean isComplete;
        @SerializedName("created_at")
        public String createdAt;
        @SerializedName("updated_at")
        public String updatedAt;
    }

    public static class ProfileRequest {
        public Integer age;
        @SerializedName("height_cm")
        public Double heightCm;
        @SerializedName("weight_kg")
        public Double weightKg;
        public String sex;
        public String lifestyle;
        @SerializedName("goal_code")
        public String goalCode;
        @SerializedName("target_weight_kg")
        public Double targetWeightKg;
    }

    public static class Norm {
        public double bmr;
        @SerializedName("activity_factor")
        public double activityFactor;
        public double tdee;
        @SerializedName("calorie_delta_pct")
        public double calorieDeltaPct;
        public double calories;
        @SerializedName("protein_g")
        public double proteinG;
        @SerializedName("fat_g")
        public double fatG;
        @SerializedName("carbs_g")
        public double carbsG;
        @SerializedName("calculated_at")
        public String calculatedAt;
    }

    // ------------------------------------------------------------
    // Дневные записи
    // ------------------------------------------------------------

    public static class NutritionValues {
        public double calories;
        @SerializedName("protein_g")
        public double proteinG;
        @SerializedName("fat_g")
        public double fatG;
        @SerializedName("carbs_g")
        public double carbsG;
    }

    public static class Pulse {
        public Integer avg;
        public Integer min;
        public Integer max;
    }

    public static class SnackInfo {
        public boolean allowed;
        @SerializedName("remaining_calories")
        public double remainingCalories;
    }

    public static class RecommendationShort {
        public String id;
        public String status;
        @SerializedName("created_at")
        public String createdAt;
    }

    public static class MealShort {
        public String id;
        @SerializedName("meal_type")
        public String mealType;
        public String name;
        @SerializedName("portion_grams")
        public Double portionGrams;
        public Double calories;
        @SerializedName("protein_g")
        public Double proteinG;
        @SerializedName("fat_g")
        public Double fatG;
        @SerializedName("carbs_g")
        public Double carbsG;
        @SerializedName("analysis_status")
        public String analysisStatus;
        @SerializedName("is_corrected")
        public boolean isCorrected;
    }

    public static class DailyEntry {
        public String id;
        public String date;
        @SerializedName("weight_kg")
        public Double weightKg;
        public Integer steps;
        public Pulse pulse;
        public String wellbeing;
        public NutritionValues norm;
        public NutritionValues totals;
        public NutritionValues balance;
        public List<MealShort> meals;
        public RecommendationShort recommendation;
        public SnackInfo snack;
        @SerializedName("created_at")
        public String createdAt;
        @SerializedName("updated_at")
        public String updatedAt;
    }

    public static class DailyEntryRequest {
        @SerializedName("weight_kg")
        public Double weightKg;
        public Integer steps;
        @SerializedName("pulse_avg")
        public Integer pulseAvg;
        @SerializedName("pulse_min")
        public Integer pulseMin;
        @SerializedName("pulse_max")
        public Integer pulseMax;
        public String wellbeing;
    }

    public static class DailyEntryListItem {
        public String date;
        @SerializedName("is_filled")
        public boolean isFilled;
        @SerializedName("weight_kg")
        public Double weightKg;
        public Integer steps;
        @SerializedName("total_calories")
        public double totalCalories;
        @SerializedName("norm_calories")
        public Double normCalories;
    }

    public static class DailyEntryListResponse {
        public List<DailyEntryListItem> items;
    }

    // ------------------------------------------------------------
    // Блюда
    // ------------------------------------------------------------

    public static class Meal {
        public String id;
        @SerializedName("daily_entry_id")
        public String dailyEntryId;
        public String date;
        @SerializedName("meal_type")
        public String mealType;
        public String name;
        @SerializedName("photo_url")
        public String photoUrl;
        @SerializedName("portion_grams")
        public Double portionGrams;
        public Double calories;
        @SerializedName("protein_g")
        public Double proteinG;
        @SerializedName("fat_g")
        public Double fatG;
        @SerializedName("carbs_g")
        public Double carbsG;
        public String source;
        @SerializedName("analysis_status")
        public String analysisStatus;
        @SerializedName("is_corrected")
        public boolean isCorrected;
        @SerializedName("corrected_at")
        public String correctedAt;
        public Double confidence;
        @SerializedName("needs_review")
        public boolean needsReview;
        @SerializedName("analysis_error")
        public String analysisError;
        @SerializedName("created_at")
        public String createdAt;
        @SerializedName("updated_at")
        public String updatedAt;
    }

    public static class MealManualCreate {
        @SerializedName("meal_type")
        public String mealType;
        public String name;
        @SerializedName("portion_grams")
        public Double portionGrams;
        public Double calories;
        @SerializedName("protein_g")
        public Double proteinG;
        @SerializedName("fat_g")
        public Double fatG;
        @SerializedName("carbs_g")
        public Double carbsG;
    }

    public static class MealPatch {
        public String name;
        @SerializedName("portion_grams")
        public Double portionGrams;
        public Double calories;
        @SerializedName("protein_g")
        public Double proteinG;
        @SerializedName("fat_g")
        public Double fatG;
        @SerializedName("carbs_g")
        public Double carbsG;
    }

    public static class MealPatchResponse {
        public Meal meal;
        @SerializedName("daily_totals")
        public NutritionValues dailyTotals;
    }

    public static class MealPhotoAccepted {
        @SerializedName("meal_id")
        public String mealId;
        @SerializedName("analysis_id")
        public String analysisId;
        @SerializedName("analysis_status")
        public String analysisStatus;
        @SerializedName("poll_url")
        public String pollUrl;
        @SerializedName("estimated_seconds")
        public int estimatedSeconds;
    }

    // ------------------------------------------------------------
    // Рекомендации
    // ------------------------------------------------------------

    public static class RecommendationAccepted {
        @SerializedName("recommendation_id")
        public String recommendationId;
        public String status;
        @SerializedName("poll_url")
        public String pollUrl;
    }

    public static class Recommendation {
        public String id;
        public String date;
        public String status;
        public RecommendationContent content;
        @SerializedName("balance_snapshot")
        public Object balanceSnapshot;
        @SerializedName("model_name")
        public String modelName;
        @SerializedName("error_message")
        public String errorMessage;
        @SerializedName("created_at")
        public String createdAt;
        @SerializedName("completed_at")
        public String completedAt;
    }

    public static class RecommendationContent {
        public String summary;
        @SerializedName("nutrition_advice")
        public List<String> nutritionAdvice;
        @SerializedName("activity_advice")
        public List<String> activityAdvice;
        public List<Recipe> recipes;
    }

    public static class Recipe {
        public String title;
        public String description;
        public Double calories;
        @SerializedName("protein_g")
        public Double proteinG;
        @SerializedName("fat_g")
        public Double fatG;
        @SerializedName("carbs_g")
        public Double carbsG;
        public List<String> ingredients;
        public List<String> steps;
    }

    public static class RecommendationListResponse {
        public List<RecommendationShort> items;
    }

    // ------------------------------------------------------------
    // Перекус и статистика
    // ------------------------------------------------------------

    public static class SnackRequest {
        @SerializedName("device_id")
        public String deviceId;

        public SnackRequest(String deviceId) {
            this.deviceId = deviceId;
        }
    }

    public static class SnackResponse {
        public boolean allowed;
        public String reason;
        public String message;
        public String date;
        @SerializedName("calories_consumed")
        public double caloriesConsumed;
        @SerializedName("daily_norm")
        public double dailyNorm;
        @SerializedName("remaining_calories")
        public double remainingCalories;
        @SerializedName("checked_at")
        public String checkedAt;
    }

    public static class CalendarResponse {
        public int year;
        public int month;
        public List<CalendarDay> days;
    }

    public static class CalendarDay {
        public String date;
        @SerializedName("is_filled")
        public boolean isFilled;
        @SerializedName("has_meals")
        public boolean hasMeals;
        @SerializedName("weight_kg")
        public Double weightKg;
        public Integer steps;
        @SerializedName("total_calories")
        public double totalCalories;
        @SerializedName("norm_calories")
        public Double normCalories;
    }
}
