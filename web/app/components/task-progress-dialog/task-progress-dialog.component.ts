import { ChangeDetectorRef, Component, Inject, OnDestroy, OnInit, Optional } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import { Subscription, switchMap, takeWhile, timer } from 'rxjs';
import { ConfigService, TaskStatus } from '../../services/config.service';

export interface TaskProgressDialogData {
  created?: number;
  updated?: number;
  initialStatus?: TaskStatus;
}

@Component({
  selector: 'app-task-progress-dialog',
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
  templateUrl: './task-progress-dialog.component.html',
  styleUrls: ['./task-progress-dialog.component.css']
})
export class TaskProgressDialogComponent implements OnInit, OnDestroy {
  updating = true;
  warming = false;
  running = true;
  hasError = false;
  errorMessage = '';
  created?: number;
  updated?: number;
  private pollSub?: Subscription;

  constructor(
    private dialogRef: MatDialogRef<TaskProgressDialogComponent>,
    private configService: ConfigService,
    private translate: TranslateService,
    private cdr: ChangeDetectorRef,
    @Optional() @Inject(MAT_DIALOG_DATA) data?: TaskProgressDialogData
  ) {
    this.created = data?.created;
    this.updated = data?.updated;
    if (data?.initialStatus) {
      this.applyStatus(data.initialStatus);
    }
  }

  ngOnInit(): void {
    this.dialogRef.disableClose = true;
    this.startPolling();
  }

  ngOnDestroy(): void {
    this.pollSub?.unsubscribe();
    this.dialogRef.disableClose = false;
  }

  get updateStepState(): 'done' | 'active' | 'pending' {
    if (this.updating) {
      return 'active';
    }
    return 'done';
  }

  get warmStepState(): 'done' | 'active' | 'pending' {
    if (this.warming) {
      return 'active';
    }
    if (!this.running && !this.hasError) {
      return 'done';
    }
    return 'pending';
  }

  get doneStepState(): 'done' | 'active' | 'pending' {
    if (!this.running && !this.hasError) {
      return 'done';
    }
    return 'pending';
  }

  private startPolling(): void {
    this.pollSub?.unsubscribe();
    this.pollSub = timer(0, 5000)
      .pipe(
        switchMap(() => this.configService.getTaskStatus()),
        takeWhile((status) => status.running, true)
      )
      .subscribe({
        next: (status) => {
          this.applyStatus(status);
          this.dialogRef.disableClose = this.running;
          this.cdr.detectChanges();
        },
        error: () => {
          this.running = false;
          this.hasError = true;
          this.errorMessage = this.translate.instant('TASKS.STATUS_ERROR');
          this.dialogRef.disableClose = false;
          this.cdr.detectChanges();
        }
      });
  }

  private applyStatus(status: TaskStatus): void {
    this.updating = !!status.updating;
    this.warming = !!status.warming;
    this.running = !!status.running;
  }
}
