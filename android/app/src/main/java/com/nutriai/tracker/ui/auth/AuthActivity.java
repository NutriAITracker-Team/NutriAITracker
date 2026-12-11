package com.nutriai.tracker.ui.auth;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.EditText;

import androidx.appcompat.app.AppCompatActivity;

import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;
import com.nutriai.tracker.databinding.ActivityAuthBinding;
import com.nutriai.tracker.ui.main.MainActivity;
import com.nutriai.tracker.util.UiUtils;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class AuthActivity extends AppCompatActivity {

    private ActivityAuthBinding binding;
    private boolean registerMode = false;
    private boolean loading = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        binding = ActivityAuthBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());

        if (SessionManager.getInstance(this).isLoggedIn()) {
            openMain();
            return;
        }

        binding.submitButton.setOnClickListener(view -> submit());
        binding.switchModeButton.setOnClickListener(view -> {
            registerMode = !registerMode;
            updateModeUi();
            UiUtils.hideError(binding.errorText);
        });
        updateModeUi();
    }

    private void updateModeUi() {
        binding.confirmPasswordLayout.setVisibility(registerMode ? View.VISIBLE : View.GONE);
        binding.submitButton.setText(registerMode ? R.string.register : R.string.login);
        binding.switchModeButton.setText(
                registerMode ? R.string.switch_to_login : R.string.switch_to_register
        );
    }

    private void submit() {
        if (loading) {
            return;
        }

        String email = text(binding.emailInput).trim();
        String password = text(binding.passwordInput);
        String confirm = text(binding.confirmPasswordInput);

        UiUtils.hideError(binding.errorText);

        if (email.isEmpty() || password.isEmpty()) {
            UiUtils.showError(binding.errorText, getString(R.string.auth_error_empty));
            return;
        }
        if (password.length() < 8) {
            UiUtils.showError(binding.errorText, getString(R.string.auth_error_password_short));
            return;
        }
        if (registerMode && !password.equals(confirm)) {
            UiUtils.showError(binding.errorText, getString(R.string.auth_error_password_mismatch));
            return;
        }

        setLoading(true);
        Call<ApiModels.TokenResponse> call;
        if (registerMode) {
            call = ApiClient.get(this).service().register(
                    new ApiModels.RegisterRequest(email, password, confirm)
            );
        } else {
            call = ApiClient.get(this).service().login(
                    new ApiModels.LoginRequest(email, password)
            );
        }

        call.enqueue(new Callback<>() {
            @Override
            public void onResponse(Call<ApiModels.TokenResponse> call,
                                   Response<ApiModels.TokenResponse> response) {
                setLoading(false);
                if (response.isSuccessful()
                        && response.body() != null
                        && response.body().accessToken != null) {
                    SessionManager.getInstance(AuthActivity.this).saveSession(response.body());
                    openMain();
                } else {
                    UiUtils.showError(binding.errorText, ApiErrorParser.message(response));
                }
            }

            @Override
            public void onFailure(Call<ApiModels.TokenResponse> call, Throwable throwable) {
                setLoading(false);
                UiUtils.showError(binding.errorText,
                        getString(R.string.error_network));
            }
        });
    }

    private void setLoading(boolean value) {
        loading = value;
        binding.submitButton.setEnabled(!value);
        if (value) {
            binding.submitButton.setText(R.string.loading);
        } else {
            binding.submitButton.setText(registerMode ? R.string.register : R.string.login);
        }
    }

    private void openMain() {
        startActivity(new Intent(this, MainActivity.class));
        finish();
    }

    private String text(EditText input) {
        return input.getText() != null ? input.getText().toString() : "";
    }
}
