package com.nutriai.tracker.util;

import android.content.Context;
import android.view.View;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import com.google.android.material.progressindicator.LinearProgressIndicator;

import java.text.DecimalFormat;
import java.text.DecimalFormatSymbols;
import java.util.Locale;

public final class UiUtils {

    private UiUtils() {
    }

    public static Double parseDouble(EditText input) {
        String raw = input.getText() != null ? input.getText().toString().trim() : "";
        if (raw.isEmpty()) {
            return null;
        }
        try {
            return Double.parseDouble(raw.replace(',', '.'));
        } catch (NumberFormatException exc) {
            return null;
        }
    }

    public static Integer parseInt(EditText input) {
        String raw = input.getText() != null ? input.getText().toString().trim() : "";
        if (raw.isEmpty()) {
            return null;
        }
        try {
            return Integer.parseInt(raw);
        } catch (NumberFormatException exc) {
            return null;
        }
    }

    public static void setText(EditText input, Object value) {
        if (value == null) {
            input.setText("");
        } else if (value instanceof Double) {
            input.setText(formatNumber((Double) value));
        } else {
            input.setText(String.valueOf(value));
        }
    }

    public static String formatNumber(double value) {
        DecimalFormat format = new DecimalFormat(
                "0.#",
                DecimalFormatSymbols.getInstance(Locale.US)
        );
        return format.format(value);
    }

    public static String formatNumber(Double value) {
        return value == null ? "—" : formatNumber(value.doubleValue());
    }

    public static void toast(Context context, String message) {
        Toast.makeText(context, message, Toast.LENGTH_SHORT).show();
    }

    public static void showError(TextView view, String message) {
        if (message == null || message.isEmpty()) {
            hideError(view);
            return;
        }
        view.setText(message);
        view.setVisibility(View.VISIBLE);
    }

    public static void hideError(TextView view) {
        view.setText("");
        view.setVisibility(View.GONE);
    }

    public static void setLoading(LinearProgressIndicator indicator, boolean loading) {
        indicator.setVisibility(loading ? View.VISIBLE : View.GONE);
    }

    public static String mealTypeLabel(String mealType) {
        if ("breakfast".equals(mealType)) {
            return "Завтрак";
        }
        if ("lunch".equals(mealType)) {
            return "Обед";
        }
        if ("dinner".equals(mealType)) {
            return "Ужин";
        }
        if ("snack".equals(mealType)) {
            return "Перекус";
        }
        return "Приём пищи";
    }
}
