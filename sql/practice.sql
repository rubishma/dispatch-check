-- 仅使用当前会话临时表
CREATE TEMPORARY TABLE dispatch_demo (
  order_id VARCHAR(20) PRIMARY KEY,
  issue VARCHAR(20) NOT NULL,
  resolved BOOLEAN DEFAULT FALSE
);
INSERT INTO dispatch_demo (order_id, issue) VALUES
('OD002','late'),('OD009','late'),('OD017','late'),('OD025','late'),
('OD003','missing_tracking'),('OD021','missing_tracking');
SELECT issue, COUNT(*) AS total FROM dispatch_demo GROUP BY issue;
UPDATE dispatch_demo SET resolved=TRUE WHERE order_id='OD002';
SELECT COUNT(*) AS pending FROM dispatch_demo WHERE resolved=FALSE;
