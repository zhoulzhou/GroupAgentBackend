-- GroupAgent 数据库初始化脚本
-- 对应 MySQL 8.0 + utf8mb4

CREATE DATABASE IF NOT EXISTS groupagent
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE groupagent;

-- 用户表
CREATE TABLE IF NOT EXISTS groupagent_user (
    uid VARCHAR(36) PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    avatar VARCHAR(500) DEFAULT NULL,
    is_admin BOOLEAN DEFAULT FALSE,
    create_time BIGINT NOT NULL,
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 群组表
CREATE TABLE IF NOT EXISTS groupagent_group (
    group_id VARCHAR(36) PRIMARY KEY,
    group_name VARCHAR(200) NOT NULL,
    `desc` TEXT DEFAULT NULL,
    create_time BIGINT NOT NULL,
    owner_uid VARCHAR(36) NOT NULL,
    INDEX idx_owner_uid (owner_uid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Agent 配置表
CREATE TABLE IF NOT EXISTS groupagent_agent_config (
    agent_id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    avatar VARCHAR(500) DEFAULT NULL,
    system_prompt TEXT NOT NULL,
    llm_provider VARCHAR(50) NOT NULL,
    llm_model VARCHAR(100) NOT NULL,
    llm_api_key VARCHAR(255) NOT NULL DEFAULT '',
    enable_web_search BOOLEAN DEFAULT FALSE,
    status BOOLEAN DEFAULT TRUE,
    create_time BIGINT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 群组-Agent 绑定表
CREATE TABLE IF NOT EXISTS groupagent_group_agent_bind (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    group_id VARCHAR(36) NOT NULL,
    agent_id VARCHAR(36) NOT NULL,
    create_time BIGINT NOT NULL,
    UNIQUE KEY uq_group_agent (group_id, agent_id),
    INDEX idx_group_id (group_id),
    INDEX idx_agent_id (agent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 研讨归档记录表
CREATE TABLE IF NOT EXISTS groupagent_discuss_record (
    record_id VARCHAR(36) PRIMARY KEY,
    group_id VARCHAR(36) NOT NULL,
    topic VARCHAR(500) NOT NULL DEFAULT '',
    agent_list JSON DEFAULT NULL,
    full_chat JSON DEFAULT NULL,
    summary TEXT NOT NULL DEFAULT '',
    start_time BIGINT NOT NULL DEFAULT 0,
    end_time BIGINT NOT NULL DEFAULT 0,
    create_time BIGINT NOT NULL,
    INDEX idx_group_id (group_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 群聊消息表
CREATE TABLE IF NOT EXISTS groupagent_group_message (
    msg_id VARCHAR(36) PRIMARY KEY,
    group_id VARCHAR(36) NOT NULL,
    sender_uid VARCHAR(36) NOT NULL,
    sender_name VARCHAR(100) NOT NULL,
    sender_type VARCHAR(20) NOT NULL,
    sender_agent_id VARCHAR(36) DEFAULT NULL,
    content TEXT NOT NULL DEFAULT '',
    attachments JSON DEFAULT NULL,
    timestamp BIGINT NOT NULL,
    is_discuss_command BOOLEAN DEFAULT FALSE,
    INDEX idx_group_id (group_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;