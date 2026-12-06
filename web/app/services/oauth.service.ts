import {Injectable, Injector} from '@angular/core';
import {APIService} from './api.service';
import {Observable, throwError} from 'rxjs';
import {HttpHeaders, HttpParams} from '@angular/common/http';
import {Router} from '@angular/router';
import moment from 'moment';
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

    userInfoData: any = null;

    constructor(
        protected override injector: Injector,
        private localStorage: LocalStorageService,
        private router: Router
    ) {
        super(injector, 'oauth')
    }

    storeTokens(token: OIDCToken) {
        const existing = this.localStorage.get('oidc') as OIDCToken | null;
        const payload = jwtDecode(token.access_token) as OIDCToken;
        this.localStorage.set('oidc', Object.assign({}, existing || {}, token, {
            'refresh_token': token.refresh_token || existing?.refresh_token,
            'created_on': moment().toISOString(),
            'role': payload.profile.role
        }));
    }


    resetTokens() {
        this.localStorage.remove('oidc')
    }

    getAccessToken() {
        const oidc = this.localStorage.get('oidc') as OIDCToken;
        if (oidc)
            return oidc.access_token;
        else
            return null;
    }

    refreshToken(): Observable<OIDCToken> {
        const oidc = this.localStorage.get('oidc') as OIDCToken;
        if (!oidc?.refresh_token) {
            this.resetTokens();
            this.router.navigate(['/login']);
            return throwError(() => new Error('No refresh token available'));
        }

        const headers = new HttpHeaders({
            'Refresh-Token': oidc.refresh_token,
        });
        return this.httpClient.get<OIDCToken>(`${this.END_POINT}/token`, {headers});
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
            const oidc = this.localStorage.get('oidc') as OIDCToken;
            if (!oidc) {
                this.router.navigate(['/login']);
            }

            try {
                const u = jwtDecode(oidc.access_token) as OIDCToken
                this.userInfoData = u.profile;
                return this.userInfoData;
            } catch (error) {
                this.router.navigate(['/login']);
            }
        } else {
            return this.userInfoData;
        }
        return undefined;
    }

    login(data: User): Observable<OIDCToken> {
        return this.httpClient.post<OIDCToken>(this.END_POINT + "/login", data);
    }

    logout(): Observable<OIDCToken> {
        return this.httpClient.delete<OIDCToken>(this.END_POINT + "/logout");
    }
}