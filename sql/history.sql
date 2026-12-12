-- 在独立的模拟数据库中使用。每批一行，明细只包括该批未解除项。
CREATE TABLE IF NOT EXISTS run_history (
  run_id VARCHAR(40) PRIMARY KEY,
  state ENUM('ok','failed','invalid') NOT NULL,
  pending INT UNSIGNED
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS exception_history (
  run_id VARCHAR(40) NOT NULL,
  order_id VARCHAR(20) NOT NULL,
  issue ENUM('late','missing_tracking') NOT NULL,
  PRIMARY KEY (run_id,order_id),
  FOREIGN KEY (run_id) REFERENCES run_history(run_id)
) ENGINE=InnoDB;
