import { Component, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { BreakpointObserver, Breakpoints } from '@angular/cdk/layout';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTableDataSource, MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import { FeedService } from 'app/services/feed.service';
import { ConfigService, ConfigStats } from 'app/services/config.service';
import { Feed } from 'app/models/feed';
import { FeedFormDialogComponent } from 'app/features/feeds/dialogs/feed-form-dialog/feed-form-dialog.component';
import { DefaultPageMeta, PageMeta } from 'app/models/shared';
import { MatPaginatorModule, PageEvent } from '@angular/material/paginator';
import { NotificationService } from 'app/services/notification.service';
import { ConfirmDialogComponent } from 'app/shared/components/confirm-dialog/confirm-dialog.component';
import { TaskProgressDialogComponent } from 'app/shared/components/task-progress-dialog/task-progress-dialog.component';

@Component({
  selector: 'app-feed-list',
  standalone: true,
  imports: [
    CommonModule, 
    MatTableModule, 
    MatButtonModule, 
    MatIconModule, 
    MatCardModule, 
    MatDialogModule, 
    MatPaginatorModule,
    MatTooltipModule,
    FormsModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './feed-list.component.html',
  styleUrls: ['./feed-list.component.css']
})
export class FeedListComponent implements OnInit {
  feedDC: string[] = ['name', 'provider', 'type', 'format', 'risk_score', 'updated_on', 'actions'];
  feedDS: MatTableDataSource<Feed>;
  feedPA: PageMeta;
  searchQuery = signal<string>('');
  stats = signal<ConfigStats | null>(null);
  isMobile = signal<boolean>(false);

  private breakpointObserver = inject(BreakpointObserver);

  constructor(
    private feedService: FeedService,
    private configService: ConfigService,
    private dialog: MatDialog,
    private translate: TranslateService,
    private notificationService: NotificationService
  ) {
    this.feedDS = new MatTableDataSource<Feed>();
    this.feedPA = new DefaultPageMeta();

    this.breakpointObserver
      .observe(Breakpoints.XSmall)
      .pipe(takeUntilDestroyed())
      .subscribe(result => this.isMobile.set(result.matches));
  }

  onSearchInput(event: Event) {
    const filterValue = (event.target as HTMLInputElement).value;
    this.searchQuery.set(filterValue);
  }

  onSearch() {
    this.feedPA.page = 1;
    this.updateGridTable();
  }

  clearFilter() {
    this.searchQuery.set('');
    this.feedPA.page = 1;
    this.updateGridTable();
  }

  ngOnInit() {
    this.updateGridTable();
    this.loadStats();
  }

  loadStats() {
    this.configService.getStats().subscribe({
      next: (data) => this.stats.set(data),
      error: () => {}
    });
  }

  updateGridTable() {
    const query = this.searchQuery().trim();
    const request$ = query
      ? this.feedService.getByName(query, this.feedPA)
      : this.feedService.get(this.feedPA);

    request$.subscribe(res => {
      if (res.metadata) {
        this.feedPA.total_elements = res.metadata.total_elements;
        this.feedDS.data = res.data;
      } else {
        this.feedDS.data = [];
        this.feedPA.total_elements = 0;
      }
    });
  }

  openForm(feed?: Feed) {
    const dialogRef = this.dialog.open(FeedFormDialogComponent, {
      data: feed || null,
      width: this.isMobile() ? '95vw' : '640px',
      maxWidth: '95vw',
      panelClass: 'custom-dialog-container'
    });

    dialogRef.afterClosed().subscribe(saved => {
      if (saved) {
        const progressRef = this.dialog.open(TaskProgressDialogComponent, {
          width: '480px',
          maxWidth: '92vw',
          disableClose: true,
          panelClass: 'custom-dialog-container',
          autoFocus: false
        });
        progressRef.afterClosed().subscribe(() => {
          this.updateGridTable();
          this.loadStats();
        });
      }
    });
  }

  onRemove(id: number) {
    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      data: {
        titleKey: 'DIALOGS.CONFIRM_DELETE.TITLE',
        messageKey: 'DIALOGS.CONFIRM_DELETE.MESSAGE',
        confirmTextKey: 'ACTIONS.DELETE',
        cancelTextKey: 'ACTIONS.CANCEL',
        confirmColor: 'warn',
        icon: 'delete_outline'
      },
      panelClass: 'custom-dialog-container'
    });

    dialogRef.afterClosed().subscribe(confirmed => {
      if (confirmed) {
        this.feedService.removeById(id).subscribe({
          next: () => {
            this.notificationService.openSnackBar(this.translate.instant('NOTIFICATIONS.SUCCESS_DELETE'));
            this.updateGridTable();
            this.loadStats();
          },
          error: (err) => {
            this.notificationService.openSnackBar(err.error?.message || this.translate.instant('NOTIFICATIONS.ERROR_GENERIC'));
          }
        });
      }
    });
  }
  nextPage(event: PageEvent) {
    this.feedPA.page = event.pageIndex + 1;
    this.feedPA.per_page = event.pageSize;
    this.updateGridTable();
  }

  getFeedUrl(name: string): string {
    return this.feedService.getFeedContentUrl(name);
  }

  needsCredentialsWarning(feed: Feed): boolean {
    const provider = (feed.provider || '').toLowerCase();
    return (
      ['ipinfo', 'maxmind', 'iblocklist'].includes(provider) &&
      feed.credentials_configured === false
    );
  }
}

