package com.nutriai.tracker.ui.dashboard;

import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Space;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;

import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.nutriai.tracker.R;
import com.nutriai.tracker.data.api.ApiClient;
import com.nutriai.tracker.data.api.ApiErrorParser;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.databinding.FragmentDashboardBinding;
import com.nutriai.tracker.ui.food.AddFoodActivity;
import com.nutriai.tracker.ui.food.EditMealActivity;
import com.nutriai.tracker.ui.main.MainActivity;
import com.nutriai.tracker.ui.recommendations.RecommendationsActivity;
import com.nutriai.tracker.util.DateUtils;
import com.nutriai.tracker.util.UiUtils;

import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class DashboardFragment extends Fragment {

    private static final String STATE_SELECTED_DATE = "selected_date";
    private static final String STATE_DISPLAYED_MONTH = "displayed_month";

    private FragmentDashboardBinding binding;
    private MealAdapter mealAdapter;
    private LocalDate selectedDate = DateUtils.today();
    private YearMonth displayedMonth = YearMonth.now();
    private List<ApiModels.CalendarDay> calendarDays;
    private boolean loading = false;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater,
                             @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentDashboardBinding.inflate(inflater, container, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        if (savedInstanceState != null) {
            String savedDate = savedInstanceState.getString(STATE_SELECTED_DATE);
            String savedMonth = savedInstanceState.getString(STATE_DISPLAYED_MONTH);
            if (savedDate != null) {
                selectedDate = DateUtils.parse(savedDate);
            }
            if (savedMonth != null) {
                displayedMonth = YearMonth.parse(savedMonth);
            }
        }

        binding.calendarMonthText.setText(DateUtils.monthTitle(displayedMonth));
        binding.prevMonthButton.setOnClickListener(v -> changeMonth(-1));
        binding.nextMonthButton.setOnClickListener(v -> changeMonth(1));
        updateMonthButtons();
        renderCalendar();

        mealAdapter = new MealAdapter(meal -> openMeal(meal.id));
        binding.mealsRecyclerView.setLayoutManager(new LinearLayoutManager(requireContext()));
        binding.mealsRecyclerView.setAdapter(mealAdapter);

        binding.saveEntryButton.setOnClickListener(v -> saveEntry());
        binding.addFoodButton.setOnClickListener(v -> openAddFood());
        binding.recommendationsButton.setOnClickListener(v -> openRecommendations());
        binding.snackButton.setOnClickListener(v -> checkSnack());
    }

    @Override
    public void onResume() {
        super.onResume();
        if (binding != null) {
            loadDay();
        }
    }

    @Override
    public void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putString(STATE_SELECTED_DATE, DateUtils.api(selectedDate));
        outState.putString(STATE_DISPLAYED_MONTH, displayedMonth.toString());
    }

    @Override
    public void onDestroyView() {
        binding = null;
        super.onDestroyView();
    }

    private void loadDay() {
        if (binding == null) {
            return;
        }
        LocalDate requestedDate = selectedDate;
        setLoading(true);
        binding.dateText.setText(DateUtils.display(requestedDate));
        loadMonthStats();

        ApiClient.get(requireContext()).service()
                .getEntry(DateUtils.api(requestedDate))
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.DailyEntry> call,
                                           Response<ApiModels.DailyEntry> response) {
                        if (binding == null || !requestedDate.equals(selectedDate)) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful() && response.body() != null) {
                            bindEntry(response.body());
                        } else if (response.code() == 404) {
                            clearEntry();
                            loadNorm();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.toast(requireContext(), ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.DailyEntry> call, Throwable throwable) {
                        if (binding == null || !requestedDate.equals(selectedDate)) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.toast(requireContext(), getString(R.string.error_network));
                    }
                });
    }

    private void loadNorm() {
        ApiClient.get(requireContext()).service().getNorm().enqueue(new Callback<>() {
            @Override
            public void onResponse(Call<ApiModels.Norm> call,
                                   Response<ApiModels.Norm> response) {
                if (binding == null) {
                    return;
                }
                if (response.isSuccessful() && response.body() != null) {
                    binding.normCaloriesText.setText(
                            getString(
                                    R.string.norm_calories,
                                    UiUtils.formatNumber(response.body().calories)
                            )
                    );
                }
            }

            @Override
            public void onFailure(Call<ApiModels.Norm> call, Throwable throwable) {
                // Норму можно не показывать, если профиль ещё не заполнен.
            }
        });
    }

    private void loadMonthStats() {
        YearMonth requestedMonth = displayedMonth;
        ApiClient.get(requireContext()).service()
                .calendar(requestedMonth.getYear(), requestedMonth.getMonthValue())
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.CalendarResponse> call,
                                           Response<ApiModels.CalendarResponse> response) {
                        if (binding == null || !requestedMonth.equals(displayedMonth)) {
                            return;
                        }
                        if (response.isSuccessful() && response.body() != null
                                && response.body().days != null) {
                            calendarDays = response.body().days;
                            renderCalendar();

                            int filled = 0;
                            for (ApiModels.CalendarDay day : response.body().days) {
                                if (day.isFilled) {
                                    filled++;
                                }
                            }
                            binding.monthStatsText.setText(
                                    getString(
                                            R.string.month_stats,
                                            filled,
                                            response.body().days.size()
                                    )
                            );
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.CalendarResponse> call,
                                          Throwable throwable) {
                        // Статистика месяца не критична для экрана.
                    }
                });
    }

    private void changeMonth(int delta) {
        if (binding == null) {
            return;
        }
        YearMonth next = displayedMonth.plusMonths(delta);
        YearMonth current = YearMonth.now();
        if (next.isAfter(current)) {
            return;
        }

        displayedMonth = next;
        selectedDate = displayedMonth.equals(current)
                ? DateUtils.today()
                : displayedMonth.atDay(1);
        calendarDays = null;

        binding.calendarMonthText.setText(DateUtils.monthTitle(displayedMonth));
        binding.monthStatsText.setText(R.string.month_stats_default);
        updateMonthButtons();
        renderCalendar();
        loadDay();
    }

    private void updateMonthButtons() {
        if (binding == null) {
            return;
        }
        binding.prevMonthButton.setEnabled(true);
        binding.nextMonthButton.setEnabled(displayedMonth.isBefore(YearMonth.now()));
    }

    private void renderCalendar() {
        if (binding == null) {
            return;
        }
        binding.calendarContainer.removeAllViews();
        addWeekdayHeader();

        LocalDate firstDay = displayedMonth.atDay(1);
        int offset = (firstDay.getDayOfWeek().getValue() + 6) % 7;
        int daysInMonth = displayedMonth.lengthOfMonth();
        int totalSlots = offset + daysInMonth;
        int rows = (totalSlots + 6) / 7;
        int slot = 0;

        for (int rowIndex = 0; rowIndex < rows; rowIndex++) {
            LinearLayout row = new LinearLayout(requireContext());
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));

            for (int column = 0; column < 7; column++) {
                int dayNumber = slot - offset + 1;
                if (slot < offset || dayNumber > daysInMonth) {
                    addBlankCalendarCell(row);
                } else {
                    addCalendarDayCell(row, displayedMonth.atDay(dayNumber));
                }
                slot++;
            }
            binding.calendarContainer.addView(row);
        }
    }

    private void addWeekdayHeader() {
        String[] labels = getResources().getStringArray(R.array.weekday_labels);
        LinearLayout row = new LinearLayout(requireContext());
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setLayoutParams(new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        ));

        for (String label : labels) {
            TextView view = new TextView(requireContext());
            view.setText(label);
            view.setGravity(Gravity.CENTER);
            view.setTextSize(12);
            view.setTextColor(requireContext().getColor(R.color.text_secondary));
            view.setTypeface(null, Typeface.BOLD);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    0,
                    dp(28),
                    1f
            );
            params.setMargins(dp(2), 0, dp(2), dp(2));
            view.setLayoutParams(params);
            row.addView(view);
        }
        binding.calendarContainer.addView(row);
    }

    private void addBlankCalendarCell(LinearLayout row) {
        Space space = new Space(requireContext());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                0,
                dp(40),
                1f
        );
        params.setMargins(dp(2), dp(2), dp(2), dp(2));
        space.setLayoutParams(params);
        row.addView(space);
    }

    private void addCalendarDayCell(LinearLayout row, LocalDate date) {
        TextView cell = new TextView(requireContext());
        cell.setText(String.valueOf(date.getDayOfMonth()));
        cell.setGravity(Gravity.CENTER);
        cell.setTextSize(14);

        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                0,
                dp(40),
                1f
        );
        params.setMargins(dp(2), dp(2), dp(2), dp(2));
        cell.setLayoutParams(params);

        boolean future = date.isAfter(DateUtils.today());
        ApiModels.CalendarDay info = findCalendarDay(date);
        boolean filled = info != null && info.isFilled;

        if (date.equals(selectedDate)) {
            cell.setBackgroundResource(R.drawable.bg_calendar_day_selected);
            cell.setTextColor(requireContext().getColor(R.color.white));
            cell.setTypeface(null, Typeface.BOLD);
        } else if (filled) {
            cell.setBackgroundResource(R.drawable.bg_calendar_day_filled);
            cell.setTextColor(requireContext().getColor(R.color.green_900));
            cell.setTypeface(null, Typeface.BOLD);
        } else if (date.equals(DateUtils.today())) {
            cell.setBackgroundResource(R.drawable.bg_calendar_day_today);
            cell.setTextColor(requireContext().getColor(R.color.green_700));
            cell.setTypeface(null, Typeface.BOLD);
        } else {
            cell.setBackground(null);
            cell.setTextColor(requireContext().getColor(R.color.text_primary));
        }

        if (future) {
            cell.setAlpha(0.35f);
            cell.setEnabled(false);
        } else {
            cell.setOnClickListener(v -> {
                selectedDate = date;
                renderCalendar();
                loadDay();
            });
        }
        row.addView(cell);
    }

    private ApiModels.CalendarDay findCalendarDay(LocalDate date) {
        if (calendarDays == null) {
            return null;
        }
        String iso = DateUtils.api(date);
        for (ApiModels.CalendarDay day : calendarDays) {
            if (iso.equals(day.date)) {
                return day;
            }
        }
        return null;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void bindEntry(ApiModels.DailyEntry entry) {
        if (binding == null) {
            return;
        }
        binding.entryHintText.setVisibility(View.GONE);
        binding.dateText.setText(DateUtils.display(DateUtils.parse(entry.date)));

        if (entry.norm != null) {
            binding.normCaloriesText.setText(
                    getString(
                            R.string.norm_calories,
                            UiUtils.formatNumber(entry.norm.calories)
                    )
            );
        } else {
            binding.normCaloriesText.setText(R.string.no_data);
        }

        if (entry.balance != null) {
            double balance = entry.balance.calories;
            if (balance < 0) {
                binding.balanceText.setText(getString(
                        R.string.balance_deficit,
                        UiUtils.formatNumber(Math.abs(balance))
                ));
            } else if (balance > 0) {
                binding.balanceText.setText(getString(
                        R.string.balance_surplus,
                        UiUtils.formatNumber(balance)
                ));
            } else {
                binding.balanceText.setText(R.string.balance_even);
            }
            binding.balanceText.setVisibility(View.VISIBLE);
        } else {
            binding.balanceText.setVisibility(View.GONE);
        }

        if (entry.totals != null) {
            binding.totalCaloriesText.setText(UiUtils.formatNumber(entry.totals.calories));
            binding.proteinText.setText(UiUtils.formatNumber(entry.totals.proteinG));
            binding.fatText.setText(UiUtils.formatNumber(entry.totals.fatG));
            binding.carbsText.setText(UiUtils.formatNumber(entry.totals.carbsG));
        }

        UiUtils.setText(binding.weightInput, entry.weightKg);
        UiUtils.setText(binding.stepsInput, entry.steps);
        if (entry.pulse != null) {
            UiUtils.setText(binding.pulseAvgInput, entry.pulse.avg);
            UiUtils.setText(binding.pulseMinInput, entry.pulse.min);
            UiUtils.setText(binding.pulseMaxInput, entry.pulse.max);
        } else {
            UiUtils.setText(binding.pulseAvgInput, null);
            UiUtils.setText(binding.pulseMinInput, null);
            UiUtils.setText(binding.pulseMaxInput, null);
        }
        UiUtils.setText(binding.wellbeingInput, entry.wellbeing);

        List<ApiModels.MealShort> meals = entry.meals;
        mealAdapter.submitList(meals);
        binding.emptyMealsText.setVisibility(
                meals == null || meals.isEmpty() ? View.VISIBLE : View.GONE
        );
    }

    private void clearEntry() {
        if (binding == null) {
            return;
        }
        binding.entryHintText.setVisibility(View.VISIBLE);
        binding.totalCaloriesText.setText("0");
        binding.proteinText.setText("0");
        binding.fatText.setText("0");
        binding.carbsText.setText("0");
        binding.normCaloriesText.setText("—");
        binding.balanceText.setVisibility(View.GONE);
        UiUtils.setText(binding.weightInput, null);
        UiUtils.setText(binding.stepsInput, null);
        UiUtils.setText(binding.pulseAvgInput, null);
        UiUtils.setText(binding.pulseMinInput, null);
        UiUtils.setText(binding.pulseMaxInput, null);
        UiUtils.setText(binding.wellbeingInput, null);
        mealAdapter.submitList(null);
        binding.emptyMealsText.setVisibility(View.VISIBLE);
    }

    private void saveEntry() {
        if (binding == null || loading) {
            return;
        }
        LocalDate requestedDate = selectedDate;

        ApiModels.DailyEntryRequest request = new ApiModels.DailyEntryRequest();
        request.weightKg = UiUtils.parseDouble(binding.weightInput);
        request.steps = UiUtils.parseInt(binding.stepsInput);
        request.pulseAvg = UiUtils.parseInt(binding.pulseAvgInput);
        request.pulseMin = UiUtils.parseInt(binding.pulseMinInput);
        request.pulseMax = UiUtils.parseInt(binding.pulseMaxInput);
        String wellbeing = text(binding.wellbeingInput).trim();
        request.wellbeing = wellbeing.isEmpty() ? null : wellbeing;

        if (request.weightKg == null
                && request.steps == null
                && request.pulseAvg == null
                && request.pulseMin == null
                && request.pulseMax == null
                && request.wellbeing == null) {
            UiUtils.toast(requireContext(), getString(R.string.entry_error_empty));
            return;
        }

        if (request.pulseAvg != null
                && request.pulseMin != null
                && request.pulseMax != null
                && (request.pulseMin > request.pulseAvg
                || request.pulseAvg > request.pulseMax)) {
            UiUtils.toast(requireContext(), getString(R.string.entry_error_pulse));
            return;
        }

        setLoading(true);
        ApiClient.get(requireContext()).service()
                .upsertEntry(DateUtils.api(requestedDate), request)
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.DailyEntry> call,
                                           Response<ApiModels.DailyEntry> response) {
                        if (binding == null || !requestedDate.equals(selectedDate)) {
                            return;
                        }
                        setLoading(false);
                        if (response.isSuccessful() && response.body() != null) {
                            bindEntry(response.body());
                            UiUtils.toast(requireContext(), getString(R.string.entry_saved));
                            loadMonthStats();
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.toast(requireContext(), ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.DailyEntry> call, Throwable throwable) {
                        if (binding == null || !requestedDate.equals(selectedDate)) {
                            return;
                        }
                        setLoading(false);
                        UiUtils.toast(requireContext(), getString(R.string.error_network));
                    }
                });
    }

    private void checkSnack() {
        ApiClient.get(requireContext()).service()
                .snackStatus()
                .enqueue(new Callback<>() {
                    @Override
                    public void onResponse(Call<ApiModels.SnackResponse> call,
                                           Response<ApiModels.SnackResponse> response) {
                        if (binding == null) {
                            return;
                        }
                        if (response.isSuccessful() && response.body() != null) {
                            showSnackDialog(response.body());
                        } else if (response.code() == 401) {
                            forceLogout();
                        } else {
                            UiUtils.toast(requireContext(), ApiErrorParser.message(response));
                        }
                    }

                    @Override
                    public void onFailure(Call<ApiModels.SnackResponse> call,
                                          Throwable throwable) {
                        if (binding == null) {
                            return;
                        }
                        UiUtils.toast(requireContext(), getString(R.string.error_network));
                    }
                });
    }

    private void showSnackDialog(ApiModels.SnackResponse snack) {
        String title = getString(snack.allowed ? R.string.snack_allowed : R.string.snack_denied);
        String message = (snack.message != null ? snack.message : "")
                + "\n\n"
                + getString(R.string.snack_remaining,
                UiUtils.formatNumber(snack.remainingCalories));
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(title)
                .setMessage(message)
                .setPositiveButton(R.string.snack_close, null)
                .show();
    }

    private void openAddFood() {
        Intent intent = new Intent(requireContext(), AddFoodActivity.class);
        intent.putExtra(AddFoodActivity.EXTRA_DATE, DateUtils.api(selectedDate));
        startActivity(intent);
    }

    private void openRecommendations() {
        Intent intent = new Intent(requireContext(), RecommendationsActivity.class);
        intent.putExtra(RecommendationsActivity.EXTRA_DATE, DateUtils.api(selectedDate));
        startActivity(intent);
    }

    private void openMeal(String mealId) {
        if (mealId == null) {
            return;
        }
        Intent intent = new Intent(requireContext(), EditMealActivity.class);
        intent.putExtra(EditMealActivity.EXTRA_MEAL_ID, mealId);
        startActivity(intent);
    }

    private void forceLogout() {
        if (getActivity() instanceof MainActivity) {
            ((MainActivity) requireActivity()).forceLogout();
        }
    }

    private void setLoading(boolean value) {
        loading = value;
        if (binding != null) {
            UiUtils.setLoading(binding.dashboardProgress, value);
            binding.saveEntryButton.setEnabled(!value);
        }
    }

    private String text(EditText input) {
        return input.getText() != null ? input.getText().toString() : "";
    }
}
