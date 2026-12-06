import {HttpErrorResponse, HttpInterceptorFn} from '@angular/common/http';
import {BehaviorSubject, catchError, filter, finalize, switchMap, take, throwError} from 'rxjs';
import {inject, NgZone} from '@angular/core';
import {Router} from '@angular/router';

import {APIErrorResponse} from '../models/shared';
import {OIDCToken} from '../models/oauth';
import {OAuthService} from '../services/oauth.service';
import {NotificationService} from "../services/notification.service";

let isRefreshing = false;
const refreshTokenSubject = new BehaviorSubject<string | null>(null);

export const JwtInterceptor: HttpInterceptorFn = (req, next) => {

    const ngZone = inject(NgZone);
    const router = inject(Router);
    const authService = inject(OAuthService);
    const notificationService = inject(NotificationService);

    const isAuthEndpoint = req.url.includes('/oauth/login') || req.url.includes('/oauth/token');
    const accessToken = authService.getAccessToken();
    let authReq = req;
    if (accessToken && !isAuthEndpoint) {
        authReq = req.clone({
            headers: req.headers.set('Authorization', `Bearer ${accessToken}`)
        });
    }
    if (!req.headers.has('Content-Type')) {
        if (req.body instanceof FormData) {
            authReq = authReq.clone({
                headers: authReq.headers
                    .set('Pragma', 'no-cache')
            });
        } else {
            authReq = authReq.clone({
                headers: authReq.headers
                    .set('Content-Type', 'application/json')
                    .set('Pragma', 'no-cache')
            });
        }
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

    return next(authReq).pipe(
        catchError((err: any) => {
            if (err instanceof HttpErrorResponse) {
                if ((err.status === 401 || err.status === 403) && !isAuthEndpoint) {
                    if (!isRefreshing) {
                        isRefreshing = true;
                        refreshTokenSubject.next(null);

                        return authService.refreshToken().pipe(
                            switchMap((newTokens: OIDCToken) => {
                                authService.storeTokens(newTokens);
                                refreshTokenSubject.next(newTokens.access_token);
                                const clonedRequest = authReq.clone({
                                    setHeaders: {
                                        Authorization: `Bearer ${newTokens.access_token}`
                                    }
                                });
                                return next(clonedRequest);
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
                        switchMap((token) => {
                            const clonedRequest = authReq.clone({
                                setHeaders: {
                                    Authorization: `Bearer ${token}`
                                }
                            });
                            return next(clonedRequest);
                        })
                    );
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
