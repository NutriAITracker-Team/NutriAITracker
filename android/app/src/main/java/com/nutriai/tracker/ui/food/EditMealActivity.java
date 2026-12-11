package com.nutriai.tracker.ui.food;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.EditText;

import androidx.appcompat.app.AppCompatActivity;

import com.bumptech.glide.Glide;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;
import com.nutriai.tracker.databinding.ActivityEditMealBinding;
import com.nutriai.tracker.ui.auth.AuthActivity;
import com.nutriai.tracker.util.UiUtils;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class EditMealActivity extends AppCompatActivity {

    public static final String EXTRA_MEAL_ID = "extra_meal_id";

    private ActivityEditMealBinding binding;
    private String mealId;
    private ApiModels.Meal meal;
    private boolean loading = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        binding = ActivityEditMealBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());

        mealId = getIntent().getStringExtra(EXTRA_MEAL_ID);
        if (mealId == null || mealId.isEmpty()) {
            UiUtils.toast(this, getString(R.string.meal_not_found));
            finish();
            return;
        }

        binding.saveButton.setOnClickListener(view -> saveMeal());
        binding.deleteButton.setOnClickListener(view -> confirmDelete());
        loadMeal();
    }

    private void loadMeal() {
        setLoading(true);
        ApiClient.get(this).service()
                .getMeal(mealId)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Meal> call,
                                           Response<ApiModels.Meal> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful() && response.body() != null) {
                            meal = response.body();
                            bindMeal(meal);
                        } else if (response.code() == 404) {
                            UiUtils.toast(EditMealActivity.this,
                                    getString(R.string.meal_not_found));
                            finish();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.Meal> call, Throwable throwable) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void bindMeal(ApiModels.Meal value) {
        binding.mealStatusText.setText(statusText(value));

        binding.dishNameInput.setText(value.name != null ? value.name : "");
        UiUtils.setText(binding.portionInput, value.portionGrams);
        UiUtils.setText(binding.caloriesInput, value.calories);
        UiUtils.setText(binding.proteinInput, value.proteinG);
        UiUtils.setText(binding.fatInput, value.fatG);
        UiUtils.setText(binding.carbsInput, value.carbsG);

        if (value.analysisError != null && !value.analysisError.isEmpty()) {
            binding.analysisErrorText.setText(value.analysisError);
            binding.analysisErrorText.setVisibility(View.VISIBLE);
        } else {
            binding.analysisErrorText.setVisibility(View.GONE);
        }

        if (value.photoUrl != null && !value.photoUrl.isEmpty()) {
            binding.mealPhoto.setVisibility(View.VISIBLE);
            Glide.with(this)
                    .load(ApiClient.get(this).absoluteMediaUrl(value.photoUrl))
                    .centerCrop()
                    .into(binding.mealPhoto);
        } else {
            binding.mealPhoto.setVisibility(View.GONE);
        }

        boolean editable = !"pending".equals(value.analysisStatus)
                && !"processing".equals(value.analysisStatus);
        binding.saveButton.setEnabled(editable);
        binding.deleteButton.setEnabled(true);
    }

    private String statusText(ApiModels.Meal value) {
        StringBuilder builder = new StringBuilder();
        builder.append(UiUtils.mealTypeLabel(this, value.mealType));

        if ("pending".equals(value.analysisStatus)) {
            builder.append(" · ").append(getString(R.string.meal_status_pending));
        } else if ("processing".equals(value.analysisStatus)) {
            builder.append(" · ").append(getString(R.string.meal_status_processing));
        } else if ("failed".equals(value.analysisStatus)) {
            builder.append(" · ").append(getString(R.string.meal_status_failed));
        } else if ("completed".equals(value.analysisStatus)) {
            builder.append(" · ").append(
                    value.isCorrected
                            ? getString(R.string.meal_corrected)
                            : getString(R.string.meal_status_completed)
            );
            if (value.confidence != null) {
                builder.append(" · ")
                        .append(Math.round(value.confidence * 100))
                        .append("%");
            }
        }

        if (value.source != null) {
            builder.append(" · ")
                    .append("ai".equals(value.source)
                            ? "ИИ"
                            : getString(R.string.meal_manual));
        }
        return builder.toString();
    }

    private void saveMeal() {
        if (loading || meal == null) {
            return;
        }
        if ("pending".equals(meal.analysisStatus)
                || "processing".equals(meal.analysisStatus)) {
            UiUtils.showError(binding.errorText,
                    getString(R.string.analysis_in_progress));
            return;
        }

        UiUtils.hideError(binding.errorText);

        String name = text(binding.dishNameInput).trim();
        Double portion = UiUtils.parseDouble(binding.portionInput);
        Double calories = UiUtils.parseDouble(binding.caloriesInput);
        Double protein = UiUtils.parseDouble(binding.proteinInput);
        Double fat = UiUtils.parseDouble(binding.fatInput);
        Double carbs = UiUtils.parseDouble(binding.carbsInput);

        if (name.isEmpty()) {
            UiUtils.showError(binding.errorText, getString(R.string.meal_error_name));
            return;
        }
        if (portion == null || portion <= 0) {
            UiUtils.showError(binding.errorText, getString(R.string.meal_error_portion));
            return;
        }
        if (calories == null || protein == null || fat == null || carbs == null
                || calories < 0 || protein < 0 || fat < 0 || carbs < 0) {
            UiUtils.showError(binding.errorText, getString(R.string.meal_error_fields));
            return;
        }

        ApiModels.MealPatch request = new ApiModels.MealPatch();
        request.name = name;
        request.portionGrams = portion;
        request.calories = calories;
        request.proteinG = protein;
        request.fatG = fat;
        request.carbsG = carbs;

        setLoading(true);
        ApiClient.get(this).service()
                .patchMeal(mealId, request)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.MealPatchResponse> call,
                                           Response<ApiModels.MealPatchResponse> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful()
                                && response.body() != null
                                && response.body().meal != null) {
                            meal = response.body().meal;
                            UiUtils.toast(EditMealActivity.this,
                                    getString(R.string.meal_saved));
                            setResult(RESULT_OK);
                            finish();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.MealPatchResponse> call,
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

    private void confirmDelete() {
        if (meal == null) {
            return;
        }
        new MaterialAlertDialogBuilder(this)
                .setTitle(R.string.delete_meal_title)
                .setMessage(R.string.delete_meal_message)
                .setNegativeButton(R.string.cancel, null)
                .setPositiveButton(R.string.delete, (dialog, which) -> deleteMeal())
                .show();
    }

    private void deleteMeal() {
        if (loading) {
            return;
        }
        setLoading(true);
        ApiClient.get(this).service()
                .deleteMeal(mealId)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<Void> call, Response<Void> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful()) {
                            UiUtils.toast(EditMealActivity.this,
                                    getString(R.string.meal_deleted));
                            setResult(RESULT_OK);
                            finish();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<Void> call, Throwable throwable) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void setLoading(boolean value) {
        loading = value;
        binding.saveButton.setText(value ? R.string.loading : R.string.save);
        binding.deleteButton.setEnabled(!value && meal != null);
        binding.saveButton.setEnabled(!value
                && meal != null
                && !"pending".equals(meal.analysisStatus)
                && !"processing".equals(meal.analysisStatus));
    }

    private String text(EditText input) {
        return input.getText() != null ? input.getText().toString() : "";
    }

    private void forceLogout() {
        SessionManager.getInstance(this).clear();
        Intent intent = new Intent(this, AuthActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }
}
