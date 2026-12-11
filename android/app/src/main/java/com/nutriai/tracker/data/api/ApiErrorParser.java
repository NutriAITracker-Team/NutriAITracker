package com.nutriai.tracker.data.api;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import okhttp3.ResponseBody;
import retrofit2.Response;

public final class ApiErrorParser {

    private ApiErrorParser() {
    }

    public static String message(Response<?> response) {
        if (response == null) {
            return "Нет ответа от сервера";
        }

        try (ResponseBody errorBody = response.errorBody()) {
            if (errorBody != null) {
                String raw = errorBody.string();
                JsonObject root = JsonParser.parseString(raw).getAsJsonObject();
                if (root.has("error") && root.get("error").isJsonObject()) {
                    JsonObject error = root.getAsJsonObject("error");
                    if (error.has("message") && !error.get("message").isJsonNull()) {
                        return error.get("message").getAsString();
                    }
                }
                if (root.has("detail")) {
                    return root.get("detail").getAsString();
                }
            }
        } catch (Exception ignored) {
            // Ниже вернём сообщение по HTTP-коду.
        }

        switch (response.code()) {
            case 401:
                return "Требуется авторизация";
            case 403:
                return "Доступ запрещён";
            case 404:
                return "Данные не найдены";
            case 409:
                return "Операция конфликтует с текущим состоянием";
            case 413:
                return "Файл слишком большой";
            case 415:
                return "Неподдерживаемый формат файла";
            case 422:
                return "Проверьте введённые данные";
            case 500:
                return "Внутренняя ошибка сервера";
            case 503:
                return "Сервис временно недоступен";
            default:
                return "Ошибка сервера: " + response.code();
        }
    }
}
