import { Injectable, Injector } from '@angular/core';
import { Observable } from 'rxjs';
import { APIService } from './api.service';
import { Feed } from '../models/feed';

@Injectable({
  providedIn: 'root'
})
export class FeedService extends APIService<Feed, number> {

    constructor(
        protected override injector: Injector
    ) {
        super(injector, 'feed');
    }

    getFeedContentUrl(name: string): string {
        return `${this.END_POINT}/${encodeURIComponent(name)}`;
    }

    sync(id: number): Observable<any> {
        return this.httpClient.post(`${this.END_POINT}/${id}/sync`, {});
    }
}

