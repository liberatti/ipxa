import {HttpErrorResponse, HttpInterceptorFn, HttpRequest} from '@angular/common/http';
import {BehaviorSubject, catchError, filter, finalize, Observable, switchMap, take, throwError} from 'rxjs';
import {inject, NgZone} from '@angular/core';
import {Router} from '@angular/router';

import {APIErrorResponse} from 'app/models/shared';
import {OIDCToken} from 'app/models/oauth';
import {OAuthService} from 'app/services/oauth.service';
import {NotificationService} from "app/services/notification.service";

let isRefreshing = false;
const refreshTokenSubject = new BehaviorSubject<string | null>(null);

export const JwtInterceptor: HttpInterceptorFn = (req, next) => {

    const ngZone = inject(NgZone);
    const router = inject(Router);
    const authService = inject(OAuthService);
    const notificationService = inject(NotificationService);

    const isAuthEndpoint =
        req.url.includes('/oauth/login') ||
        req.url.includes('/oauth/token') ||
        req.url.includes('/oauth/logout');
    const isPublicEndpoint =
        isAuthEndpoint ||
        req.url.includes('/assets/') ||
        req.url.endsWith('/api/config');

    function buildRequest(baseReq: HttpRequest<unknown>, token: string | null): HttpRequest<unknown> {
        let cloned = baseReq;
        if (token && !isAuthEndpoint) {
            cloned = cloned.clone({
                headers: cloned.headers.set('Authorization', `Bearer ${token}`)
            });
        }
        if (!baseReq.headers.has('Content-Type')) {
            if (baseReq.body instanceof FormData) {
                cloned = cloned.clone({
                    headers: cloned.headers.set('Pragma', 'no-cache')
                });
            } else {
                cloned = cloned.clone({
                    headers: cloned.headers
                        .set('Content-Type', 'application/json')
                        .set('Pragma', 'no-cache')
                });
            }
        }
        return cloned;
    }

    function refreshAndRetry(baseReq: HttpRequest<unknown>): Observable<any> {
        if (!isRefreshing) {
            isRefreshing = true;
            refreshTokenSubject.next(null);

            return authService.refreshToken().pipe(
                switchMap((newTokens: OIDCToken) => {
                    authService.storeTokens(newTokens);
                    refreshTokenSubject.next(newTokens.access_token);
                    return next(buildRequest(baseReq, newTokens.access_token));
                }),
                catchError((refreshError: any) => {
                    authService.resetTokens();
                    ngZone.run(() => {
                        router.navigateByUrl('/login');
                    });
                    return throwError(() => refreshError);
                }),
                finalize(() => {
                    isRefreshing = false;
                })
            );
        }

        return refreshTokenSubject.pipe(
            filter((token): token is string => token !== null),
            take(1),
            switchMap((token) => next(buildRequest(baseReq, token)))
        );
    }

    function isAPIErrorResponse(error: any): error is APIErrorResponse {
        return (
            error?.error &&
            typeof error.error.code === 'number' &&
            typeof error.error.message === 'string' &&
            typeof error.error.method === 'string' &&
            typeof error.error.url === 'string'
        );
    }

    // Proactive refresh before sending the request if the access token is about to expire
    if (!isPublicEndpoint && authService.isTokenExpiringSoon()) {
        return refreshAndRetry(req);
    }

    const authReq = buildRequest(req, authService.getAccessToken());

    return next(authReq).pipe(
        catchError((err: any) => {
            if (err instanceof HttpErrorResponse) {
                if ((err.status === 401 || err.status === 403) && !isPublicEndpoint) {
                    return refreshAndRetry(req);
                } else {
                    if (isAPIErrorResponse(err)) {
                        notificationService.openSnackBar('[' + err.error.code + '] ' + err.error.message);
                    } else {
                        console.error('Unknown error:', {status: err.status, message: err.message});
                    }
                }
            } else {
                console.error('An error occurred:', err);
            }
            return throwError(() => err);
        })
    );
};
