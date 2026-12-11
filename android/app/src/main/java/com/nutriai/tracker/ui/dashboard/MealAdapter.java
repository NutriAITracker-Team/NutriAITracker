package com.nutriai.tracker.ui.dashboard;

import android.view.LayoutInflater;
import android.view.ViewGroup;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;

import com.nutriai.tracker.R;
import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.databinding.ItemMealBinding;
import com.nutriai.tracker.util.UiUtils;

import java.util.ArrayList;
import java.util.List;

public class MealAdapter extends RecyclerView.Adapter<MealAdapter.MealViewHolder> {

    public interface OnMealClickListener {
        void onMealClick(ApiModels.MealShort meal);
    }

    private final List<ApiModels.MealShort> items = new ArrayList<>();
    private final OnMealClickListener listener;

    public MealAdapter(OnMealClickListener listener) {
        this.listener = listener;
    }

    public void submitList(List<ApiModels.MealShort> meals) {
        items.clear();
        if (meals != null) {
            items.addAll(meals);
        }
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public MealViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        ItemMealBinding binding = ItemMealBinding.inflate(
                LayoutInflater.from(parent.getContext()),
                parent,
                false
        );
        return new MealViewHolder(binding);
    }

    @Override
    public void onBindViewHolder(@NonNull MealViewHolder holder, int position) {
        ApiModels.MealShort meal = items.get(position);
        holder.bind(meal, listener);
    }

    @Override
    public int getItemCount() {
        return items.size();
    }

    static class MealViewHolder extends RecyclerView.ViewHolder {

        private final ItemMealBinding binding;

        MealViewHolder(ItemMealBinding binding) {
            super(binding.getRoot());
            this.binding = binding;
        }

        void bind(ApiModels.MealShort meal, OnMealClickListener listener) {
            String name = meal.name;
            if (name == null || name.isEmpty()) {
                name = binding.getRoot().getContext().getString(R.string.meal_no_name);
            }
            binding.mealName.setText(name);

            String meta = UiUtils.mealTypeLabel(
                    binding.getRoot().getContext(),
                    meal.mealType
            );
            if (meal.portionGrams != null) {
                meta += " · " + UiUtils.formatNumber(meal.portionGrams) + " г";
            }
            binding.mealMeta.setText(meta);

            if (meal.calories != null) {
                binding.mealCalories.setText(
                        binding.getRoot().getContext().getString(
                                R.string.meal_calories_value,
                                UiUtils.formatNumber(meal.calories)
                        )
                );
            } else {
                binding.mealCalories.setText("—");
            }

            binding.mealStatus.setText(statusLabel(meal, binding));
            binding.getRoot().setOnClickListener(view -> listener.onMealClick(meal));
        }

        private String statusLabel(ApiModels.MealShort meal, ItemMealBinding binding) {
            String status = meal.analysisStatus != null ? meal.analysisStatus : "";
            switch (status) {
                case "pending":
                    return binding.getRoot().getContext().getString(R.string.meal_status_pending);
                case "processing":
                    return binding.getRoot().getContext().getString(R.string.meal_status_processing);
                case "failed":
                    return binding.getRoot().getContext().getString(R.string.meal_status_failed);
                case "completed":
                    return binding.getRoot().getContext().getString(
                            meal.isCorrected ? R.string.meal_corrected : R.string.meal_status_completed
                    );
                default:
                    return status;
            }
        }
    }
}
