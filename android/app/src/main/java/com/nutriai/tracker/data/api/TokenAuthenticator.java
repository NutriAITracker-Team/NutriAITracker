package com.nutriai.tracker.data.api;

import com.nutriai.tracker.data.model.ApiModels;
import com.nutriai.tracker.data.session.SessionManager;

import java.io.IOException;

import okhttp3.Authenticator;
import okhttp3.Request;
import okhttp3.Route;
import okhttp3.Response;

/**
 * При 401 синхронно обновляет access-токен через /auth/refresh
 * и повторяет исходный запрос. Если refresh не удался — очищает сессию.
 */
public final class TokenAuthenticator implements Authenticator {

    private final SessionManager session;
    private final ApiService refreshService;

    public TokenAuthenticator(SessionManager session, ApiService refreshService) {
        this.session = session;
        this.refreshService = refreshService;
    }

    @Override
    public Request authenticate(Route route, Response response) throws IOException {
        if (response.request().header("Authorization") == null) {
            // Это login/register: обновлять нечего.
            return null;
        }
        if (responseCount(response) >= 2) {
            return null;
        }

        synchronized (session) {
            String currentToken = session.getAccessToken();
            String sentToken = response.request().header("Authorization");
            if (currentToken != null && !sentToken.equals("Bearer " + currentToken)) {
                return response.request().newBuilder()
                        .header("Authorization", "Bearer " + currentToken)
                        .build();
            }

            String refresh = session.getRefreshToken();
            if (refresh == null || refresh.isEmpty()) {
                return null;
            }

            retrofit2.Response<ApiModels.TokenResponse> tokenResponse;
            try {
                tokenResponse = refreshService
                        .refresh(new ApiModels.RefreshRequest(refresh))
                        .execute();
            } catch (IOException exc) {
                return null;
            }

            if (!tokenResponse.isSuccessful() || tokenResponse.body() == null) {
                session.clear();
                return null;
            }

            ApiModels.TokenResponse body = tokenResponse.body();
            if (body.accessToken == null || body.accessToken.isEmpty()) {
                session.clear();
                return null;
            }

            session.saveSession(body);
            return response.request().newBuilder()
                    .header("Authorization", "Bearer " + body.accessToken)
                    .build();
        }
    }

    private int responseCount(Response response) {
        int result = 1;
        while ((response = response.priorResponse()) != null) {
            result++;
        }
        return result;
    }
}
