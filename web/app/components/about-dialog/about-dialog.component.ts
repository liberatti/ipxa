import { ChangeDetectorRef, Component, NgZone } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTabsModule } from '@angular/material/tabs';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import { FeedService } from '../../services/feed.service';
import { NotificationService } from '../../services/notification.service';
import { Feed } from '../../models/feed';

@Component({
  selector: 'app-about-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatTabsModule,
    MatProgressBarModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './about-dialog.component.html',
  styleUrls: ['./about-dialog.component.css']
})
export class AboutDialogComponent {
  exporting = false;
  importing = false;
  selectedFileName = '';
  pendingFeeds: Partial<Feed>[] | null = null;
  statusMessage = '';
  statusError = false;

  constructor(
    private feedService: FeedService,
    private notificationService: NotificationService,
    private translate: TranslateService,
    private ngZone: NgZone,
    private cdr: ChangeDetectorRef
  ) {}

  exportFeeds(): void {
    if (this.exporting) {
      return;
    }
    this.exporting = true;
    this.clearStatus();

    this.feedService.exportFeeds().subscribe({
      next: (res) => {
        const feeds = res?.feeds ?? [];
        const payload = JSON.stringify({ feeds }, null, 2);
        const blob = new Blob([payload], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const dateStamp = new Date().toISOString().slice(0, 10);

        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = `ipxa-feeds-${dateStamp}.json`;
        anchor.click();
        URL.revokeObjectURL(url);

        this.exporting = false;
        this.setStatus(this.translate.instant('ABOUT.DATA.EXPORT_SUCCESS'), false);
        this.cdr.detectChanges();
      },
      error: () => {
        this.exporting = false;
        const msg = this.translate.instant('ABOUT.DATA.EXPORT_ERROR');
        this.setStatus(msg, true);
        this.notificationService.openSnackBar(msg);
        this.cdr.detectChanges();
      }
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    this.clearStatus();

    if (!file) {
      this.selectedFileName = '';
      this.pendingFeeds = null;
      this.cdr.detectChanges();
      return;
    }

    this.selectedFileName = file.name;
    file.text().then((content) => {
      this.ngZone.run(() => {
        try {
          const parsed = JSON.parse(content || '');
          const feeds = Array.isArray(parsed) ? parsed : parsed?.feeds;
          if (!Array.isArray(feeds) || feeds.length === 0) {
            throw new Error('Empty or invalid feeds list');
          }
          this.pendingFeeds = feeds;
        } catch {
          this.pendingFeeds = null;
          this.setStatus(this.translate.instant('ABOUT.DATA.IMPORT_INVALID_FILE'), true);
        }
        this.cdr.detectChanges();
      });
    });
    input.value = '';
  }

  importFeeds(): void {
    if (this.importing || !this.pendingFeeds) {
      return;
    }
    const feedsToImport = this.pendingFeeds;
    this.importing = true;
    this.clearStatus();

    this.feedService.importFeeds(feedsToImport).subscribe({
      next: (res) => {
        this.importing = false;
        this.pendingFeeds = null;
        this.selectedFileName = '';
        this.setStatus(
          this.translate.instant('ABOUT.DATA.IMPORT_SUCCESS', {
            created: res?.created ?? 0,
            updated: res?.updated ?? 0
          }),
          false
        );
        this.cdr.detectChanges();
      },
      error: () => {
        this.importing = false;
        const msg = this.translate.instant('ABOUT.DATA.IMPORT_ERROR');
        this.setStatus(msg, true);
        this.notificationService.openSnackBar(msg);
        this.cdr.detectChanges();
      }
    });
  }

  private setStatus(message: string, isError: boolean): void {
    this.statusMessage = message;
    this.statusError = isError;
  }

  private clearStatus(): void {
    this.statusMessage = '';
    this.statusError = false;
  }
}
