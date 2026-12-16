import { Component, OnInit, TemplateRef, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { OAuthService } from 'app/services/oauth.service';
import { LocalStorageService } from 'app/services/local-storage.service';
import { Router } from '@angular/router';
import { IpInputComponent } from 'app/shared/components/ip-input/ip-input.component';
import { AboutDialogComponent } from 'app/shared/components/about-dialog/about-dialog.component';
import { SettingsDialogComponent } from 'app/shared/components/settings-dialog/settings-dialog.component';
import { TaskProgressDialogComponent } from 'app/shared/components/task-progress-dialog/task-progress-dialog.component';
import { ConfigService } from 'app/services/config.service';
import { environment } from 'environments/environment';

@Component({
  selector: 'app-admin-layout',
  standalone: true,
  imports: [
    CommonModule, 
    RouterModule, 
    MatToolbarModule, 
    MatIconModule,
    MatButtonModule,
    MatDialogModule,
    TranslatePipe,
    TranslateDirective,
    IpInputComponent
  ],
  templateUrl: './admin-layout.component.html',
  styleUrls: ['./admin-layout.component.css']
})
export class AdminLayoutComponent implements OnInit {
  @ViewChild('ipLookupDialog') ipLookupDialog!: TemplateRef<any>;
  readonly version = environment.version;
  private dialogRef?: MatDialogRef<any>;

  constructor(
    private oauthService: OAuthService,
    private localStorageService: LocalStorageService,
    private configService: ConfigService,
    private router: Router,
    private dialog: MatDialog
  ) {}

  ngOnInit(): void {
    this.configService.getTaskStatus().subscribe({
      next: (status) => {
        const alreadyOpen = this.dialog.openDialogs.some(
          (d) => d.componentInstance instanceof TaskProgressDialogComponent
        );
        if (status?.running && !alreadyOpen) {
          this.dialog.open(TaskProgressDialogComponent, {
            width: '480px',
            maxWidth: '92vw',
            disableClose: true,
            panelClass: 'custom-dialog-container',
            autoFocus: false,
            data: { initialStatus: status }
          });
        }
      },
      error: () => {}
    });
  }

  openIpLookupDialog() {
    this.dialogRef = this.dialog.open(this.ipLookupDialog, {
      width: '600px',
      maxWidth: '92vw',
      panelClass: 'custom-dialog-container',
      autoFocus: false
    });
  }

  openAboutDialog() {
    this.dialog.open(AboutDialogComponent, {
      width: '520px',
      maxWidth: '92vw',
      panelClass: 'custom-dialog-container',
      autoFocus: false
    });
  }

  openSettingsDialog() {
    this.dialog.open(SettingsDialogComponent, {
      width: '520px',
      maxWidth: '92vw',
      panelClass: 'custom-dialog-container',
      autoFocus: false
    });
  }

  onIpSearched() {
    this.dialogRef?.close();
  }

  logout() {
    this.oauthService.logout().subscribe({
      next: () => {
        this.oauthService.resetTokens();
        this.localStorageService.clear();
        this.router.navigate(['/login']);
      },
      error: () => {
        this.oauthService.resetTokens();
        this.localStorageService.clear();
        this.router.navigate(['/login']);
      }
    });
  }
}

