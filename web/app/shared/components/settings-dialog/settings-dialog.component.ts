import { ChangeDetectorRef, Component, NgZone } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialog, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import { FeedService } from 'app/services/feed.service';
import { ConfigService } from 'app/services/config.service';
import { NotificationService } from 'app/services/notification.service';
import { Feed } from 'app/models/feed';
import { TaskProgressDialogComponent } from 'app/shared/components/task-progress-dialog/task-progress-dialog.component';

@Component({
  selector: 'app-settings-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatProgressBarModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './settings-dialog.component.html',
  styleUrls: ['./settings-dialog.component.css']
})
export class SettingsDialogComponent {
  exporting = false;
  importing = false;
  updatingNow = false;
  selectedFileName = '';
  pendingFeeds: Partial<Feed>[] | null = null;
  statusMessage = '';
  statusError = false;

  constructor(
    private dialogRef: MatDialogRef<SettingsDialogComponent>,
    private dialog: MatDialog,
    private feedService: FeedService,
    private configService: ConfigService,
    private notificationService: NotificationService,
    private translate: TranslateService,
    private ngZone: NgZone,
    private cdr: ChangeDetectorRef
  ) {}

  get isBusy(): boolean {
    return this.exporting || this.importing || this.updatingNow;
  }

  updateNow(): void {
    if (this.isBusy) {
      return;
    }
    this.updatingNow = true;
    this.dialogRef.disableClose = true;
    this.clearStatus();

    this.configService.triggerUpdate().subscribe({
      next: () => {
        this.updatingNow = false;
        this.dialogRef.disableClose = false;
        this.dialogRef.close();
        this.dialog.open(TaskProgressDialogComponent, {
          width: '480px',
          maxWidth: '92vw',
          disableClose: true,
          panelClass: 'custom-dialog-container',
          autoFocus: false
        });
      },
      error: () => {
        this.updatingNow = false;
        this.dialogRef.disableClose = false;
        const msg = this.translate.instant('SETTINGS.DATA.UPDATE_ERROR');
        this.setStatus(msg, true);
        this.notificationService.openSnackBar(msg);
        this.cdr.detectChanges();
      }
    });
  }

  exportFeeds(): void {
    if (this.isBusy) {
      return;
    }
    this.exporting = true;
    this.dialogRef.disableClose = true;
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
        this.dialogRef.disableClose = false;
        this.setStatus(this.translate.instant('SETTINGS.DATA.EXPORT_SUCCESS'), false);
        this.cdr.detectChanges();
      },
      error: () => {
        this.exporting = false;
        this.dialogRef.disableClose = false;
        const msg = this.translate.instant('SETTINGS.DATA.EXPORT_ERROR');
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
          this.setStatus(this.translate.instant('SETTINGS.DATA.IMPORT_INVALID_FILE'), true);
        }
        this.cdr.detectChanges();
      });
    });
    input.value = '';
  }

  importFeeds(): void {
    if (this.isBusy || !this.pendingFeeds) {
      return;
    }
    const feedsToImport = this.pendingFeeds;
    this.importing = true;
    this.dialogRef.disableClose = true;
    this.clearStatus();

    this.feedService.importFeeds(feedsToImport).subscribe({
      next: (res) => {
        const created = res?.created ?? 0;
        const updated = res?.updated ?? 0;
        this.importing = false;
        this.dialogRef.disableClose = false;
        this.dialogRef.close();
        this.dialog.open(TaskProgressDialogComponent, {
          width: '480px',
          maxWidth: '92vw',
          disableClose: true,
          panelClass: 'custom-dialog-container',
          autoFocus: false,
          data: { created, updated }
        });
      },
      error: () => {
        this.importing = false;
        this.dialogRef.disableClose = false;
        const msg = this.translate.instant('SETTINGS.DATA.IMPORT_ERROR');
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
