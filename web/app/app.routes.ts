import { Routes } from '@angular/router';
import { AdminLayoutComponent } from './layouts/admin-layout/admin-layout.component';

export const routes: Routes = [
    {
        path: 'login',
        loadComponent: () =>
            import('./features/auth/login/login.component').then(m => m.LoginComponent),
    },
    {
        path: 'admin',
        component: AdminLayoutComponent,
        children: [
            {
                path: 'feeds',
                loadComponent: () =>
                    import('./features/feeds/feed-list/feed-list.component').then(
                        m => m.FeedListComponent
                    ),
            },
            { path: '', redirectTo: 'feeds', pathMatch: 'full' },
        ],
    },
    {
        path: '**',
        redirectTo: 'login',
        pathMatch: 'full',
    },
];
