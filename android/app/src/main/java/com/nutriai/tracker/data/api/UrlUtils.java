package com.nutriai.tracker.data.api;

import okhttp3.HttpUrl;

public final class UrlUtils {

    private UrlUtils() {
    }

    /**
     * Backend отдаёт /media/..., а клиенту нужен полный URL.
     * Base URL содержит /api/v1/, поэтому берём только scheme/host/port.
     */
    public static String absoluteMediaUrl(String baseUrl, String path) {
        if (path == null || path.isEmpty()) {
            return null;
        }
        if (path.startsWith("http://") || path.startsWith("https://")) {
            return path;
        }
        HttpUrl base = HttpUrl.parse(baseUrl);
        if (base == null) {
            return path;
        }
        String suffix = path.startsWith("/") ? path : "/" + path;
        return base.scheme() + "://" + base.host() + ":" + base.port() + suffix;
    }
}
