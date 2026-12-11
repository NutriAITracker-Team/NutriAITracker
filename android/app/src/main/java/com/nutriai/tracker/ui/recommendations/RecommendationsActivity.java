package com.nutriai.tracker.ui.recommendations;

import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;
import com.nutriai.tracker.databinding.ActivityRecommendationsBinding;
import com.nutriai.tracker.ui.auth.AuthActivity;
import com.nutriai.tracker.util.DateUtils;
import com.nutriai.tracker.util.UiUtils;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class RecommendationsActivity extends AppCompatActivity {

    public static final String EXTRA_DATE = "extra_date";

    private ActivityRecommendationsBinding binding;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private Runnable pollRunnable;

    private String date;
    private boolean loading = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        binding = ActivityRecommendationsBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());

        String extra = getIntent().getStringExtra(EXTRA_DATE);
        date = extra != null && !extra.isEmpty()
                ? extra
                : DateUtils.api(DateUtils.today());
        binding.dateText.setText(DateUtils.display(DateUtils.parse(date)));
        binding.generateButton.setOnClickListener(view -> generate());

        loadLatest();
    }

    private void loadLatest() {
        ApiClient.get(this).service()
                .listRecommendations(date)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.RecommendationListResponse> call,
                                           Response<ApiModels.RecommendationListResponse> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        if (response.isSuccessful()
                                && response.body() != null
                                && response.body().items != null
                                && !response.body().items.isEmpty()) {
                            ApiModels.RecommendationShort latest = response.body().items.get(0);
                            if (latest != null && latest.id != null) {
                                fetchRecommendation(latest.id);
                            }
                        } else if (response.code() == 401) {
                            forceLogout();
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.RecommendationListResponse> call,
                                          Throwable throwable) {
                        // Если истории нет, пользователь просто нажмёт кнопку.
                    }
                });
    }

    private void generate() {
        if (loading) {
            return;
        }
        UiUtils.hideError(binding.errorText);
        binding.emptyText.setVisibility(View.GONE);
        binding.contentContainer.removeAllViews();
        binding.statusText.setText(R.string.recommendation_waiting);

        setLoading(true);
        ApiClient.get(this).service()
                .createRecommendation(date)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.RecommendationAccepted> call,
                                           Response<ApiModels.RecommendationAccepted> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        if (response.isSuccessful()
                                && response.body() != null
                                && response.body().recommendationId != null) {
                            startPolling(response.body().recommendationId);
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            setLoading(false);
                            binding.statusText.setText(R.string.recommendation_failed);
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.RecommendationAccepted> call,
                                          Throwable throwable) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        binding.statusText.setText(R.string.recommendation_failed);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void fetchRecommendation(String recommendationId) {
        ApiClient.get(this).service()
                .getRecommendation(recommendationId)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Recommendation> call,
                                           Response<ApiModels.Recommendation> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        if (response.isSuccessful() && response.body() != null) {
                            handleRecommendation(response.body(), recommendationId);
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            setLoading(false);
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.Recommendation> call,
                                          Throwable throwable) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void handleRecommendation(ApiModels.Recommendation recommendation,
                                      String recommendationId) {
        if ("pending".equals(recommendation.status)
                || "processing".equals(recommendation.status)) {
            binding.emptyText.setVisibility(View.GONE);
            setLoading(true);
            binding.statusText.setText(
                    "processing".equals(recommendation.status)
                            ? R.string.recommendation_status_processing
                            : R.string.recommendation_status_pending
            );
            startPolling(recommendationId);
            return;
        }
        if ("completed".equals(recommendation.status)) {
            setLoading(false);
            binding.statusText.setText(R.string.recommendation_ready);
            render(recommendation);
            return;
        }

        setLoading(false);
        binding.statusText.setText(R.string.recommendation_failed);
        binding.emptyText.setVisibility(View.GONE);
        String message = recommendation.errorMessage != null
                ? recommendation.errorMessage
                : getString(R.string.recommendation_failed);
        UiUtils.showError(binding.errorText, message);
    }

    private void startPolling(String recommendationId) {
        handler.removeCallbacksAndMessages(null);
        pollRunnable = new Runnable() {
            private int attempts = 0;

            @Override
            public void run() {
                if (isFinishing() || isDestroyed()) {
                    return;
                }
                if (attempts >= 30) {
                    setLoading(false);
                    binding.statusText.setText(R.string.recommendation_failed);
                    UiUtils.showError(binding.errorText,
                            getString(R.string.recommendation_timeout));
                    return;
                }
                attempts++;

                ApiClient.get(RecommendationsActivity.this).service()
                        .getRecommendation(recommendationId)
                        .enqueue(new Callback<>() {
                            @Override
                            public void onResponse(Call<ApiModels.Recommendation> call,
                                                   Response<ApiModels.Recommendation> response) {
                                if (isFinishing() || isDestroyed()) {
                                    return;
                                }
                                if (response.isSuccessful() && response.body() != null) {
                                    String status = response.body().status;
                                    if ("pending".equals(status) || "processing".equals(status)) {
                                        binding.statusText.setText(
                                                "processing".equals(status)
                                                        ? R.string.recommendation_status_processing
                                                        : R.string.recommendation_status_pending
                                        );
                                        handler.postDelayed(pollRunnable, 2000);
                                    } else if ("completed".equals(status)) {
                                        setLoading(false);
                                        binding.statusText.setText(R.string.recommendation_ready);
                                        render(response.body());
                                    } else {
                                        setLoading(false);
                                        String message = response.body().errorMessage != null
                                                ? response.body().errorMessage
                                                : getString(R.string.recommendation_failed);
                                        binding.statusText.setText(R.string.recommendation_failed);
                                        UiUtils.showError(binding.errorText, message);
                                    }
                                } else if (response.code() == 401) {
                                    forceLogout();
                                } else {
                                    setLoading(false);
                                    binding.statusText.setText(R.string.recommendation_failed);
                                    UiUtils.showError(binding.errorText,
                                            ApiErrorParser.message(response));
                                }
                            }

                            @Override
                            public void onFailure(Call<ApiModels.Recommendation> call,
                                                  Throwable throwable) {
                                if (isFinishing() || isDestroyed()) {
                                    return;
                                }
                                setLoading(false);
                                binding.statusText.setText(R.string.recommendation_failed);
                                UiUtils.showError(binding.errorText,
                                        getString(R.string.error_network));
                            }
                        });
            }
        };
        handler.postDelayed(pollRunnable, 2000);
    }

    private void render(ApiModels.Recommendation recommendation) {
        binding.contentContainer.removeAllViews();
        binding.emptyText.setVisibility(View.GONE);
        UiUtils.hideError(binding.errorText);

        ApiModels.RecommendationContent content = recommendation.content;
        if (content == null) {
            UiUtils.showError(binding.errorText,
                    getString(R.string.recommendation_failed));
            return;
        }

        if (content.summary != null && !content.summary.isEmpty()) {
            addText(content.summary, 16, R.color.text_primary);
        }

        if (content.nutritionAdvice != null && !content.nutritionAdvice.isEmpty()) {
            addHeading(getString(R.string.nutrition_advice));
            for (String advice : content.nutritionAdvice) {
                addBullet(advice);
            }
        }

        if (content.activityAdvice != null && !content.activityAdvice.isEmpty()) {
            addHeading(getString(R.string.activity_advice));
            for (String advice : content.activityAdvice) {
                addBullet(advice);
            }
        }

        if (content.recipes != null && !content.recipes.isEmpty()) {
            addHeading(getString(R.string.recipes));
            for (ApiModels.Recipe recipe : content.recipes) {
                addRecipe(recipe);
            }
        }
    }

    private void addRecipe(ApiModels.Recipe recipe) {
        if (recipe == null) {
            return;
        }
        addSubheading(recipe.title != null ? recipe.title : getString(R.string.recipes));

        if (recipe.description != null && !recipe.description.isEmpty()) {
            addText(recipe.description, 15, R.color.text_secondary);
        }

        String calories = recipe.calories != null
                ? UiUtils.formatNumber(recipe.calories)
                : "—";
        String protein = recipe.proteinG != null
                ? UiUtils.formatNumber(recipe.proteinG)
                : "—";
        String fat = recipe.fatG != null
                ? UiUtils.formatNumber(recipe.fatG)
                : "—";
        String carbs = recipe.carbsG != null
                ? UiUtils.formatNumber(recipe.carbsG)
                : "—";
        addText(
                getString(R.string.recipe_calories, calories, protein, fat, carbs),
                13,
                R.color.green_700
        );

        if (recipe.ingredients != null && !recipe.ingredients.isEmpty()) {
            addText(getString(R.string.ingredients) + ":", 14, R.color.text_primary);
            for (String ingredient : recipe.ingredients) {
                addBullet(ingredient);
            }
        }

        if (recipe.steps != null && !recipe.steps.isEmpty()) {
            addText(getString(R.string.steps_label) + ":", 14, R.color.text_primary);
            for (String step : recipe.steps) {
                addBullet(step);
            }
        }
    }

    private void addHeading(String text) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(19);
        view.setTypeface(Typeface.DEFAULT_BOLD);
        view.setTextColor(getColor(R.color.text_primary));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = dp(18);
        view.setLayoutParams(params);
        binding.contentContainer.addView(view);
    }

    private void addSubheading(String text) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(17);
        view.setTypeface(Typeface.DEFAULT_BOLD);
        view.setTextColor(getColor(R.color.text_primary));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = dp(12);
        view.setLayoutParams(params);
        binding.contentContainer.addView(view);
    }

    private void addText(String text, int sizeSp, int colorRes) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(sizeSp);
        view.setTextColor(getColor(colorRes));
        view.setLineSpacing(dp(2), 1f);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = dp(4);
        view.setLayoutParams(params);
        binding.contentContainer.addView(view);
    }

    private void addBullet(String text) {
        TextView view = new TextView(this);
        view.setText("• " + text);
        view.setTextSize(15);
        view.setTextColor(getColor(R.color.text_secondary));
        view.setLineSpacing(dp(2), 1f);
        view.setGravity(Gravity.START);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = dp(2);
        view.setLayoutParams(params);
        binding.contentContainer.addView(view);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void setLoading(boolean value) {
        loading = value;
        binding.generateButton.setEnabled(!value);
        binding.generateButton.setText(
                value ? R.string.loading : R.string.generate_recommendations
        );
        UiUtils.setLoading(binding.recommendationProgress, value);
    }

    private void forceLogout() {
        SessionManager.getInstance(this).clear();
        Intent intent = new Intent(this, AuthActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
