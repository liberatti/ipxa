import {Injectable, Injector} from '@angular/core';
import {APIService} from './api.service';
import {catchError, map, Observable, of, tap} from 'rxjs';
import {HttpParams} from '@angular/common/http';
import {Router} from '@angular/router';
import {jwtDecode} from 'jwt-decode';
import {LocalStorageService} from './localstorage.service';
import {OIDCToken} from '../models/oauth';
import {User} from '../models/user';

@Injectable({
    providedIn: 'root'
})
export class UserService extends APIService<User, string> {

    constructor(
        protected override injector: Injector
    ) {
        super(injector, 'user')
    }

    updateAccount(_id: string, data: User): Observable<OIDCToken> {
        return this.httpClient.put<OIDCToken>(this.END_POINT + `/${_id}/account`, data);
    }
}


@Injectable({
    providedIn: 'root'
})
export class OAuthService extends APIService<OIDCToken, string> {

    private accessToken: string | null = null;
    private tokenExpiresAt = 0;
    userInfoData: any = null;

    constructor(
        protected override injector: Injector,
        private localStorage: LocalStorageService,
        private router: Router
    ) {
        super(injector, 'oauth')
    }

    storeTokens(token: OIDCToken) {
        this.accessToken = token.access_token;
        const payload = jwtDecode<OIDCToken & { exp?: number }>(token.access_token);
        this.tokenExpiresAt = payload.exp ? payload.exp * 1000 : 0;
        this.userInfoData = payload.profile;
        this.localStorage.remove('oidc');
    }


    resetTokens() {
        this.accessToken = null;
        this.tokenExpiresAt = 0;
        this.userInfoData = null;
        this.localStorage.remove('oidc');
    }

    getAccessToken() {
        return this.accessToken;
    }

    isTokenExpiringSoon(bufferMs = 60_000): boolean {
        if (!this.accessToken || !this.tokenExpiresAt) {
            return false;
        }
        return Date.now() >= this.tokenExpiresAt - bufferMs;
    }

    initSession(): Observable<boolean> {
        if (this.accessToken || window.location.pathname.endsWith('/login')) {
            return of(true);
        }
        return this.refreshToken().pipe(
            tap((token: OIDCToken) => this.storeTokens(token)),
            map(() => true),
            catchError(() => {
                this.resetTokens();
                return of(false);
            })
        );
    }

    refreshToken(): Observable<OIDCToken> {
        return this.httpClient.get<OIDCToken>(`${this.END_POINT}/token`, {
            withCredentials: true
        });
    }

    authorizeCode(provider: String, code: String): Observable<OIDCToken> {
        let params = new HttpParams();
        params = params.append('code', `${code}`);
        return this.httpClient.get<any>(this.END_POINT + `/${provider}/callback`, {params: params});
    }

    isRole(role: string) {
        const ui = this.userInfo();
        if (ui) {
            return ui.role == role;
        }
        return false;
    }

    userInfo(): User | undefined {
        if (!this.userInfoData) {
            if (!this.accessToken) {
                return undefined;
            }

            try {
                const u = jwtDecode(this.accessToken) as OIDCToken;
                this.userInfoData = u.profile;
                return this.userInfoData;
            } catch (error) {
                this.resetTokens();
                this.router.navigate(['/login']);
            }
        } else {
            return this.userInfoData;
        }
        return undefined;
    }

    login(data: User): Observable<OIDCToken> {
        return this.httpClient.post<OIDCToken>(this.END_POINT + "/login", data, {
            withCredentials: true
        });
    }

    logout(): Observable<OIDCToken> {
        return this.httpClient.delete<OIDCToken>(this.END_POINT + "/logout", {
            withCredentials: true
        });
    }
}