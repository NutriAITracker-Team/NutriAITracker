package com.nutriai.tracker.ui.profile;

import android.content.Intent;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;

import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;
import com.nutriai.tracker.databinding.FragmentProfileBinding;
import com.nutriai.tracker.ui.auth.AuthActivity;
import com.nutriai.tracker.ui.main.MainActivity;
import com.nutriai.tracker.util.UiUtils;

import java.util.ArrayList;
import java.util.List;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class ProfileFragment extends Fragment {

    private FragmentProfileBinding binding;
    private final List<String> goalCodes = new ArrayList<>();
    private String selectedGoalCode;
    private boolean loading = false;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater,
                             @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentProfileBinding.inflate(inflater, container, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        setupSexSpinner();
        setupLifestyleSpinner();
        setupGoalSpinner();

        String email = SessionManager.getInstance(requireContext()).getEmail();
        binding.emailText.setText(email != null ? email : "");

        binding.saveButton.setOnClickListener(v -> saveProfile());
        binding.logoutButton.setOnClickListener(v -> confirmLogout());

        loadGoals();
        loadProfile();
    }

    @Override
    public void onDestroyView() {
        binding = null;
        super.onDestroyView();
    }

    private void setupSexSpinner() {
        ArrayAdapter<CharSequence> adapter = ArrayAdapter.createFromResource(
                requireContext(),
                R.array.sex_labels,
                android.R.layout.simple_spinner_item
        );
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        binding.sexSpinner.setAdapter(adapter);
        binding.sexSpinner.setSelection(0);
    }

    private void setupLifestyleSpinner() {
        ArrayAdapter<CharSequence> adapter = ArrayAdapter.createFromResource(
                requireContext(),
                R.array.lifestyle_labels,
                android.R.layout.simple_spinner_item
        );
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        binding.lifestyleSpinner.setAdapter(adapter);
        binding.lifestyleSpinner.setSelection(2);
    }

    private void setupGoalSpinner() {
        List<String> labels = new ArrayList<>();
        labels.add(getString(R.string.goal_none));
        goalCodes.clear();
        goalCodes.add(null);

        ArrayAdapter<String> adapter = new ArrayAdapter<>(
                requireContext(),
                android.R.layout.simple_spinner_item,
                labels
        );
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        binding.goalSpinner.setAdapter(adapter);
        binding.goalSpinner.setSelection(0);
    }

    private void loadGoals() {
        ApiClient.get(requireContext()).service()
                .goals()
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.GoalsResponse> call,
                                           Response<ApiModels.GoalsResponse> response) {
                        if (binding == null) {
                            return;
                        }
                        if (response.isSuccessful()
                                && response.body() != null
                                && response.body().items != null) {
                            List<String> labels = new ArrayList<>();
                            labels.add(getString(R.string.goal_none));
                            goalCodes.clear();
                            goalCodes.add(null);

                            for (ApiModels.Goal goal : response.body().items) {
                                String title = goal.titleRu != null
                                        ? goal.titleRu
                                        : goal.code;
                                labels.add(title);
                                goalCodes.add(goal.code);
                            }

                            ArrayAdapter<String> adapter = new ArrayAdapter<>(
                                    requireContext(),
                                    android.R.layout.simple_spinner_item,
                                    labels
                            );
                            adapter.setDropDownViewResource(
                                    android.R.layout.simple_spinner_dropdown_item
                            );
                            binding.goalSpinner.setAdapter(adapter);
                            selectGoal(selectedGoalCode);
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.toast(requireContext(), ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.GoalsResponse> call,
                                          Throwable throwable) {
                        if (binding != null) {
                            UiUtils.toast(requireContext(), getString(R.string.error_network));
                        }
                    }
                });
    }

    private void loadProfile() {
        setLoading(true);
        ApiClient.get(requireContext()).service()
                .getProfile()
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Profile> call,
                                           Response<ApiModels.Profile> response) {
                        if (binding == null) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful() && response.body() != null) {
                            bindProfile(response.body());
                        } else if (response.code() == 404) {
                            clearProfile();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.Profile> call, Throwable throwable) {
                        if (binding == null) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void bindProfile(ApiModels.Profile profile) {
        if (binding == null) {
            return;
        }
        UiUtils.setText(binding.ageInput, profile.age);
        UiUtils.setText(binding.heightInput, profile.heightCm);
        UiUtils.setText(binding.weightInput, profile.weightKg);
        UiUtils.setText(binding.targetWeightInput, profile.targetWeightKg);
        selectSex(profile.sex);
        selectLifestyle(profile.lifestyle);

        selectedGoalCode = profile.goal != null ? profile.goal.code : null;
        selectGoal(selectedGoalCode);

        if (profile.dailyNorm != null) {
            ApiModels.Norm norm = profile.dailyNorm;
            binding.normText.setText(getString(
                    R.string.profile_norm,
                    UiUtils.formatNumber(norm.calories),
                    UiUtils.formatNumber(norm.proteinG),
                    UiUtils.formatNumber(norm.fatG),
                    UiUtils.formatNumber(norm.carbsG)
            ));
        } else {
            binding.normText.setText(R.string.profile_norm_empty);
        }
    }

    private void clearProfile() {
        if (binding == null) {
            return;
        }
        UiUtils.setText(binding.ageInput, null);
        UiUtils.setText(binding.heightInput, null);
        UiUtils.setText(binding.weightInput, null);
        UiUtils.setText(binding.targetWeightInput, null);
        selectSex(null);
        selectLifestyle("moderate");
        selectedGoalCode = null;
        selectGoal(null);
        binding.normText.setText(R.string.profile_norm_empty);
    }

    private void saveProfile() {
        if (loading || binding == null) {
            return;
        }
        UiUtils.hideError(binding.errorText);

        Integer age = UiUtils.parseInt(binding.ageInput);
        Double height = UiUtils.parseDouble(binding.heightInput);
        Double weight = UiUtils.parseDouble(binding.weightInput);
        Double targetWeight = UiUtils.parseDouble(binding.targetWeightInput);

        if (age == null || age < 1 || age > 120
                || height == null || height <= 0
                || weight == null || weight <= 0) {
            UiUtils.showError(binding.errorText,
                    getString(R.string.profile_error_fields));
            return;
        }
        if (targetWeight != null && targetWeight <= 0) {
            UiUtils.showError(binding.errorText,
                    getString(R.string.profile_error_fields));
            return;
        }

        String goalCode = selectedGoalCode();
        ApiModels.ProfileRequest request = new ApiModels.ProfileRequest();
        request.age = age;
        request.heightCm = height;
        request.weightKg = weight;
        request.sex = selectedSex();
        request.lifestyle = selectedLifestyle();
        request.goalCode = goalCode;
        request.targetWeightKg = targetWeight;

        setLoading(true);
        ApiClient.get(requireContext()).service()
                .upsertProfile(request)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Profile> call,
                                           Response<ApiModels.Profile> response) {
                        if (binding == null) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful() && response.body() != null) {
                            if (request.goalCode == null) {
                                clearGoal();
                            } else {
                                bindProfile(response.body());
                                UiUtils.toast(requireContext(), getString(R.string.profile_saved));
                            }
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.Profile> call, Throwable throwable) {
                        if (binding == null) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private String selectedSex() {
        int position = binding.sexSpinner.getSelectedItemPosition();
        if (position == 1) {
            return "male";
        }
        if (position == 2) {
            return "female";
        }
        return null;
    }

    private void selectSex(String sex) {
        if ("male".equals(sex)) {
            binding.sexSpinner.setSelection(1);
        } else if ("female".equals(sex)) {
            binding.sexSpinner.setSelection(2);
        } else {
            binding.sexSpinner.setSelection(0);
        }
    }

    private String selectedLifestyle() {
        int position = binding.lifestyleSpinner.getSelectedItemPosition();
        String[] values = getResources().getStringArray(R.array.lifestyle_values);
        if (position < 0 || position >= values.length) {
            return "moderate";
        }
        return values[position];
    }

    private void selectLifestyle(String lifestyle) {
        String[] values = getResources().getStringArray(R.array.lifestyle_values);
        int index = 2;
        for (int i = 0; i < values.length; i++) {
            if (values[i].equals(lifestyle)) {
                index = i;
                break;
            }
        }
        binding.lifestyleSpinner.setSelection(index);
    }

    private String selectedGoalCode() {
        int position = binding.goalSpinner.getSelectedItemPosition();
        if (position < 0 || position >= goalCodes.size()) {
            return null;
        }
        return goalCodes.get(position);
    }

    private void selectGoal(String code) {
        if (binding == null) {
            return;
        }
        if (code == null) {
            binding.goalSpinner.setSelection(0);
            return;
        }
        for (int i = 0; i < goalCodes.size(); i++) {
            if (code.equals(goalCodes.get(i))) {
                binding.goalSpinner.setSelection(i);
                return;
            }
        }
        binding.goalSpinner.setSelection(0);
    }

    private void clearGoal() {
        ApiClient.get(requireContext()).service()
                .deleteGoal()
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.Profile> call,
                                           Response<ApiModels.Profile> response) {
                        if (binding == null) {
                            return;
                        }
                        if (response.isSuccessful() && response.body() != null) {
                            bindProfile(response.body());
                            UiUtils.toast(requireContext(), getString(R.string.profile_saved));
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.showError(binding.errorText,
                                    ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.Profile> call, Throwable throwable) {
                        if (binding == null) {
                            return;
                        }
                        UiUtils.showError(binding.errorText,
                                getString(R.string.error_network));
                    }
                });
    }

    private void confirmLogout() {
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.logout)
                .setMessage(R.string.logout_confirm)
                .setNegativeButton(R.string.cancel, null)
                .setPositiveButton(R.string.logout, (dialog, which) -> logout())
                .show();
    }

    private void logout() {
        ApiClient.get(requireContext()).service().logout().enqueue(new Callback<>() {
            @Override
            public void onResponse(Call<Void> call, Response<Void> response) {
                finishLogout();
            }

            @Override
            public void onFailure(Call<Void> call, Throwable throwable) {
                finishLogout();
            }
        });
    }

    private void finishLogout() {
        if (getContext() == null) {
            return;
        }
        SessionManager.getInstance(requireContext()).clear();
        Intent intent = new Intent(requireContext(), AuthActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        requireActivity().finish();
    }

    private void forceLogout() {
        if (getActivity() instanceof MainActivity) {
            ((MainActivity) requireActivity()).forceLogout();
        }
    }

    private void setLoading(boolean value) {
        loading = value;
        if (binding == null) {
            return;
        }
        UiUtils.setLoading(binding.profileProgress, value);
        binding.saveButton.setEnabled(!value);
        binding.logoutButton.setEnabled(!value);
    }
}
