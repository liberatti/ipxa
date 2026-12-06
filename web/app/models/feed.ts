export interface FeedCredentials {
  token?: string;
  username?: string;
  password?: string;
  account_id?: string;
  license_key?: string;
}

export interface Feed {
  _id?: number;
  name: string;
  slug: string;
  provider: string;
  type: 'reputation' | 'bypass' | 'geo';
  source?: string;
  data?: string[];
  description: string;
  format: 'embedded' | 'cdir_text' | 'cdir_gz' | 'custom';
  update_interval: 'hourly' | 'daily';
  updated_on?: string;
  risk_score: number;
  geo_score?: number;
  credentials?: FeedCredentials;
  credentials_configured?: boolean;
}
