import { Injectable, Injector } from '@angular/core';
import { Observable } from 'rxjs';
import { APIService } from './api.service';
import { Feed } from 'app/models/feed';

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

    exportFeeds(): Observable<{ feeds: Feed[] }> {
        return this.httpClient.get<{ feeds: Feed[] }>(`${this.END_POINT}/export`);
    }

    importFeeds(feeds: Partial<Feed>[]): Observable<{ created: number; updated: number; total: number }> {
        return this.httpClient.post<{ created: number; updated: number; total: number }>(
            `${this.END_POINT}/import`,
            { feeds }
        );
    }
}

