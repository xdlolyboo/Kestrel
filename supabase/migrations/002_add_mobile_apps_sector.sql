-- Add 'mobile_apps' vertical to companies and weekly_digests sector constraints
ALTER TABLE companies DROP CONSTRAINT IF EXISTS companies_sector_check;
ALTER TABLE companies
    ADD CONSTRAINT companies_sector_check
    CHECK (sector IN ('fintech', 'gaming', 'mobile_apps'));

ALTER TABLE weekly_digests DROP CONSTRAINT IF EXISTS weekly_digests_sector_check;
ALTER TABLE weekly_digests
    ADD CONSTRAINT weekly_digests_sector_check
    CHECK (sector IN ('all', 'fintech', 'gaming', 'mobile_apps'));
