-- Tabel data sensor (sesuaikan jika tim database sudah punya tabel sendiri)
CREATE TABLE IF NOT EXISTS data_sensor (
  id INT AUTO_INCREMENT PRIMARY KEY,
  waktu DATETIME NOT NULL,
  node_id VARCHAR(10) NOT NULL,
  suhu_udara FLOAT, rh_udara FLOAT, lux FLOAT,
  suhu_tanah_10 FLOAT, suhu_tanah_30 FLOAT NULL,
  sm_10 FLOAT, sm_30 FLOAT, sm_50 FLOAT,
  INDEX idx_node_waktu (node_id, waktu)
);

-- Status kran terakhir per node (untuk logika histeresis)
CREATE TABLE IF NOT EXISTS status_kran (
  node_id VARCHAR(10) PRIMARY KEY,
  kran_on TINYINT(1) NOT NULL DEFAULT 0,
  diperbarui TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
