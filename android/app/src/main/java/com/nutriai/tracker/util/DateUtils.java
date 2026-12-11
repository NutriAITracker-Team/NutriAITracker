package com.nutriai.tracker.util;

import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.Locale;

public final class DateUtils {

    private static final DateTimeFormatter API_DATE = DateTimeFormatter.ISO_LOCAL_DATE;
    private static final DateTimeFormatter DISPLAY_DATE =
            DateTimeFormatter.ofPattern("d MMMM yyyy", Locale.forLanguageTag("ru"));
    private static final DateTimeFormatter MONTH_TITLE =
            DateTimeFormatter.ofPattern("LLLL yyyy", Locale.forLanguageTag("ru"));

    private DateUtils() {
    }

    public static LocalDate today() {
        return LocalDate.now();
    }

    public static String api(LocalDate date) {
        return date.format(API_DATE);
    }

    public static LocalDate parse(String value) {
        if (value == null || value.isEmpty()) {
            return today();
        }
        try {
            return LocalDate.parse(value, API_DATE);
        } catch (DateTimeParseException exc) {
            return today();
        }
    }

    public static String display(LocalDate date) {
        return date.format(DISPLAY_DATE);
    }

    public static String monthTitle(YearMonth month) {
        String title = month.atDay(1).format(MONTH_TITLE);
        if (title.isEmpty()) {
            return title;
        }
        return Character.toUpperCase(title.charAt(0)) + title.substring(1);
    }
}
