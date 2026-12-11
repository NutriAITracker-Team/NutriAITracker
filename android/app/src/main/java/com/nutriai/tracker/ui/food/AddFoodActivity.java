package com.nutriai.tracker.ui.food;

import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.widget.ArrayAdapter;
import android.widget.EditText;

import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AppCompatActivity;

import com.bumptech.glide.Glide;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;
import com.nutriai.tracker.databinding.ActivityAddFoodBinding;
import com.nutriai.tracker.ui.auth.AuthActivity;
import com.nutriai.tracker.util.DateUtils;
import com.nutriai.tracker.util.UiUtils;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;

import okhttp3.MediaType;
import okhttp3.MultipartBody;
import okhttp3.RequestBody;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class AddFoodActivity extends AppCompatActivity {

    public static final String EXTRA_DATE = "extra_date";

    private static final int MAX_PHOTO_BYTES = 10 * 1024 * 1024;

    private ActivityAddFoodBinding binding;
    private ActivityResultLauncher<String> pickImage;
    private final Handler handler = new Handler(Looper.getMainLooper());

    private String date;
    private String[] mealTypeValues;
    private Uri selectedImageUri;
    private Runnable pollRunnable;
    private boolean loading = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        binding = ActivityAddFoodBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());

        String extra = getIntent().getStringExtra(EXTRA_DATE);
        date = extra != null && !extra.isEmpty()
                ? extra
                : DateUtils.api(DateUtils.today());
        binding.dateText.setText(DateUtils.display(DateUtils.parse(date)));

        mealTypeValues = getResources().getStringArray(R.array.meal_type_values);
        ArrayAdapter<CharSequence> adapter = ArrayAdapter.createFromResource(
                this,
                R.array.meal_type_labels,
                android.R.layout.simple_spinner_item
        );
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        binding.mealTypeSpinner.setAdapter(adapter);

        pickImage = registerForActivityResult(
                new ActivityResultContracts.GetContent(),
                uri -> {
                    if (uri == null) {
                        return;
                    }
                    selectedImageUri = uri;
                    binding.uploadPhotoButton.setEnabled(true);
                    binding.photoStatusText.setText(R.string.photo_selected);
                    UiUtils.hideError(binding.errorText);
                    Glide.with(this)
                            .load(uri)
                            .centerCrop()
                            .into(binding.photoPreview);
                }
        );

        binding.choosePhotoButton.setOnClickListener(view -> pickImage.launch("image/*"));
        binding.uploadPhotoButton.setOnClickListener(view -> uploadPhoto());
        binding.saveManualButton.setOnClickListener(view -> saveManual());
    }

    private void uploadPhoto() {
        if (loading) {
            return;
        }
        if (selectedImageUri == null) {
            UiUtils.showError(binding.errorText, getString(R.string.photo_not_selected));
            return;
        }

        UiUtils.hideError(binding.errorText);

        String mime = getContentResolver().getType(selectedImageUri);
        if (mime == null) {
            mime = "image/jpeg";
        }
        mime = normalizeMime(mime);
        if (!isSupportedMime(mime)) {
            UiUtils.showError(binding.errorText, getString(R.string.photo_error_type));
            return;
        }

        byte[] bytes;
        try (InputStream input = getContentResolver().openInputStream(selectedImageUri)) {
            if (input == null) {
                throw new IOException("input stream is null");
            }
            bytes = readBytes(input);
        } catch (IOException exc) {
            UiUtils.showError(binding.errorText, getString(R.string.photo_error_read));
            return;
        }

        if (bytes.length > MAX_PHOTO_BYTES) {
            UiUtils.showError(binding.errorText, getString(R.string.photo_error_large));
            return;
        }

        String fileName = fileNameFor(selectedImageUri, mime);
        MediaType mediaType = MediaType.parse(mime);
        RequestBody fileBody = RequestBody.create(mediaType, bytes);
        MultipartBody.Part photo = MultipartBody.Part.createFormData(
                "photo",
                fileName,
                fileBody
        );
        RequestBody mealTypeBody = RequestBody.create(
                MediaType.parse("text/plain"),
                selectedMealType()
        );

        setLoading(true);
        binding.photoStatusText.setText(R.string.photo_uploading);

        ApiClient.get(this).service()
                .uploadMealPhoto(date, mealTypeBody, photo)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.MealPhotoAccepted> call,
                                           Response<ApiModels.MealPhotoAccepted> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        if (response.isSuccessful()
                                && response.body() != null
                                && response.body().mealId != null) {
                            binding.photoStatusText.setText(R.string.photo_analyzing);
                            startPolling(response.body().mealId);
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            setLoading(false);
                            binding.photoStatusText.setText(R.string.photo_failed);
                            UiUtils.showError(binding.errorText, ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.MealPhotoAccepted> call,
                                          Throwable throwable) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        binding.photoStatusText.setText(R.string.photo_failed);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void startPolling(String mealId) {
        handler.removeCallbacksAndMessages(null);
        pollRunnable = new Runnable() {
            private int attempts = 0;

            @Override
            public void run() {
                if (isFinishing() || isDestroyed()) {
                    return;
                }
                if (attempts >= 15) {
                    setLoading(false);
                    binding.photoStatusText.setText(R.string.photo_poll_timeout);
                    return;
                }
                attempts++;

                ApiClient.get(AddFoodActivity.this).service()
                        .getMeal(mealId)
                        .enqueue(new Callback<>() {
                            @Override
                            public void onResponse(Call<ApiModels.Meal> call,
                                                   Response<ApiModels.Meal> response) {
                                if (isFinishing() || isDestroyed()) {
                                    return;
                                }
                                if (response.isSuccessful() && response.body() != null) {
                                    String status = response.body().analysisStatus;
                                    if ("pending".equals(status) || "processing".equals(status)) {
                                        handler.postDelayed(pollRunnable, 2000);
                                    } else if ("completed".equals(status)) {
                                        setLoading(false);
                                        showCompleted(response.body());
                                    } else if ("failed".equals(status)) {
                                        setLoading(false);
                                        showFailed(response.body());
                                    } else {
                                        handler.postDelayed(pollRunnable, 2000);
                                    }
                                } else if (response.code() == 401) {
                                    forceLogout();
                                } else {
                                    setLoading(false);
                                    binding.photoStatusText.setText(R.string.photo_failed);
                                    UiUtils.showError(
                                            binding.errorText,
                                            ApiErrorParser.message(response)
                                    );
                                }
                            }

                            @Override
                            public void onFailure(Call<ApiModels.Meal> call,
                                                  Throwable throwable) {
                                if (isFinishing() || isDestroyed()) {
                                    return;
                                }
                                setLoading(false);
                                binding.photoStatusText.setText(R.string.photo_failed);
                                UiUtils.showError(
                                        binding.errorText,
                                        getString(R.string.error_network)
                                );
                            }
                        });
            }
        };
        handler.postDelayed(pollRunnable, 2000);
    }

    private void showCompleted(ApiModels.Meal meal) {
        String name = meal.name != null && !meal.name.isEmpty()
                ? meal.name
                : getString(R.string.meal_no_name);
        String calories = meal.calories != null
                ? UiUtils.formatNumber(meal.calories) + " ккал"
                : "—";
        binding.photoStatusText.setText(
                getString(R.string.photo_done) + ": " + name + ", " + calories
        );

        String message = name + "\n" + calories;
        if (meal.needsReview) {
            message += "\n\nИИ не очень уверен в результате. Проверьте данные.";
        }

        new MaterialAlertDialogBuilder(this)
                .setTitle(R.string.photo_done)
                .setMessage(message)
                .setCancelable(false)
                .setPositiveButton(R.string.edit, (dialog, which) -> {
                    openEditMeal(meal.id);
                    setResult(RESULT_OK);
                    finish();
                })
                .setNegativeButton(R.string.ok, (dialog, which) -> {
                    setResult(RESULT_OK);
                    finish();
                })
                .show();
    }

    private void showFailed(ApiModels.Meal meal) {
        String message = meal.analysisError != null
                ? meal.analysisError
                : getString(R.string.photo_failed);
        binding.photoStatusText.setText(R.string.photo_failed);

        new MaterialAlertDialogBuilder(this)
                .setTitle(R.string.photo_failed)
                .setMessage(message)
                .setCancelable(false)
                .setPositiveButton(R.string.edit, (dialog, which) -> {
                    openEditMeal(meal.id);
                    setResult(RESULT_OK);
                    finish();
                })
                .setNegativeButton(R.string.ok, (dialog, which) -> finish())
                .show();
    }

    private void saveManual() {
        if (loading) {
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
        if (calories == null || protein == null || fat == null || carbs == null) {
            UiUtils.showError(binding.errorText, getString(R.string.meal_error_fields));
            return;
        }
        if (calories < 0 || protein < 0 || fat < 0 || carbs < 0) {
            UiUtils.showError(binding.errorText, getString(R.string.meal_error_fields));
            return;
        }

        ApiModels.MealManualCreate request = new ApiModels.MealManualCreate();
        request.mealType = selectedMealType();
        request.name = name;
        request.portionGrams = portion;
        request.calories = calories;
        request.proteinG = protein;
        request.fatG = fat;
        request.carbsG = carbs;

        setLoading(true);
        ApiClient.get(this).service()
                .createMeal(date, request)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Meal> call,
                                           Response<ApiModels.Meal> response) {
                        if (isFinishing() || isDestroyed()) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful()) {
                            UiUtils.toast(AddFoodActivity.this, getString(R.string.meal_saved));
                            setResult(RESULT_OK);
                            finish();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText, ApiErrorParser.message(response));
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

    private void openEditMeal(String mealId) {
        if (mealId == null) {
            return;
        }
        Intent intent = new Intent(this, EditMealActivity.class);
        intent.putExtra(EditMealActivity.EXTRA_MEAL_ID, mealId);
        startActivity(intent);
    }

    private void setLoading(boolean value) {
        loading = value;
        binding.choosePhotoButton.setEnabled(!value);
        binding.uploadPhotoButton.setEnabled(!value && selectedImageUri != null);
        binding.saveManualButton.setEnabled(!value);
        binding.mealTypeSpinner.setEnabled(!value);
        UiUtils.setLoading(binding.photoProgress, value);
    }

    private String selectedMealType() {
        int position = binding.mealTypeSpinner.getSelectedItemPosition();
        if (position < 0 || position >= mealTypeValues.length) {
            return "breakfast";
        }
        return mealTypeValues[position];
    }

    private String normalizeMime(String mime) {
        if ("image/jpg".equalsIgnoreCase(mime)) {
            return "image/jpeg";
        }
        return mime.toLowerCase(Locale.ROOT);
    }

    private boolean isSupportedMime(String mime) {
        return "image/jpeg".equals(mime)
                || "image/png".equals(mime)
                || "image/webp".equals(mime);
    }

    private String fileNameFor(Uri uri, String mime) {
        String name = null;
        try (Cursor cursor = getContentResolver().query(
                uri,
                new String[]{OpenableColumns.DISPLAY_NAME},
                null,
                null,
                null
        )) {
            if (cursor != null && cursor.moveToFirst()) {
                int index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (index >= 0) {
                    name = cursor.getString(index);
                }
            }
        } catch (Exception ignored) {
            // Ниже подставим имя по умолчанию.
        }

        if (name == null || name.isEmpty()) {
            name = "meal_" + System.currentTimeMillis() + extensionFor(mime);
        }
        if (!name.contains(".")) {
            name += extensionFor(mime);
        }
        return name;
    }

    private String extensionFor(String mime) {
        if ("image/png".equals(mime)) {
            return ".png";
        }
        if ("image/webp".equals(mime)) {
            return ".webp";
        }
        return ".jpg";
    }

    private byte[] readBytes(InputStream input) throws IOException {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int read;
        while ((read = input.read(buffer)) != -1) {
            output.write(buffer, 0, read);
        }
        return output.toByteArray();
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

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
