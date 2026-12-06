--
-- PostgreSQL database dump
--

\restrict khhUdkgBNrxMZVXhpJTPdA2YW1Q0cUX91ksME0DysqhCmIMnd4PSD17v6Ph646K

-- Dumped from database version 17.12
-- Dumped by pg_dump version 17.12

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: __EFMigrationsHistory; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."__EFMigrationsHistory" (
    "MigrationId" character varying(150) NOT NULL,
    "ProductVersion" character varying(32) NOT NULL
);


--
-- Name: alert_episodes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alert_episodes (
    id uuid NOT NULL,
    device_id character varying(128) NOT NULL,
    metric character varying(128) NOT NULL,
    opened_at timestamp with time zone NOT NULL,
    closed_at timestamp with time zone,
    last_value double precision NOT NULL
);


--
-- Name: alert_states; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alert_states (
    device_id character varying(128) NOT NULL,
    metric character varying(128) NOT NULL,
    last_value double precision NOT NULL,
    episode_id uuid,
    active boolean NOT NULL,
    breaches integer NOT NULL,
    normals integer NOT NULL,
    opened_at timestamp with time zone
);


--
-- Name: devices; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.devices (
    device_id character varying(128) NOT NULL,
    name character varying(128) NOT NULL,
    last_contact_at timestamp with time zone,
    latest_measured_at timestamp with time zone,
    latest_json jsonb,
    last_status_json jsonb,
    last_status_at timestamp with time zone
);


--
-- Name: measurements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.measurements (
    id uuid NOT NULL,
    device_id character varying(128) NOT NULL,
    report_id character varying(96) NOT NULL,
    measured_at timestamp with time zone NOT NULL,
    immutable_json jsonb NOT NULL,
    received_at timestamp with time zone NOT NULL,
    stored_at timestamp with time zone NOT NULL,
    temperature_c double precision NOT NULL,
    humidity_rh double precision NOT NULL,
    eco2_ppm integer NOT NULL,
    aqi integer NOT NULL,
    valid boolean NOT NULL,
    source character varying(128) NOT NULL,
    replayed boolean NOT NULL
);


--
-- Name: status_requests; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.status_requests (
    command_id uuid NOT NULL,
    device_id character varying(128) NOT NULL,
    requested_at timestamp with time zone NOT NULL,
    replied_at timestamp with time zone,
    reply_json jsonb
);


--
-- Name: threshold_settings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.threshold_settings (
    device_id character varying(128) NOT NULL,
    temperature_min double precision NOT NULL,
    temperature_max double precision NOT NULL,
    humidity_min double precision NOT NULL,
    humidity_max double precision NOT NULL,
    eco2_max integer NOT NULL,
    aqi_max integer NOT NULL
);


--
-- Name: __EFMigrationsHistory PK___EFMigrationsHistory; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."__EFMigrationsHistory"
    ADD CONSTRAINT "PK___EFMigrationsHistory" PRIMARY KEY ("MigrationId");


--
-- Name: alert_episodes PK_alert_episodes; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_episodes
    ADD CONSTRAINT "PK_alert_episodes" PRIMARY KEY (id);


--
-- Name: alert_states PK_alert_states; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_states
    ADD CONSTRAINT "PK_alert_states" PRIMARY KEY (device_id, metric);


--
-- Name: devices PK_devices; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT "PK_devices" PRIMARY KEY (device_id);


--
-- Name: measurements PK_measurements; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT "PK_measurements" PRIMARY KEY (id);


--
-- Name: status_requests PK_status_requests; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.status_requests
    ADD CONSTRAINT "PK_status_requests" PRIMARY KEY (command_id);


--
-- Name: threshold_settings PK_threshold_settings; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.threshold_settings
    ADD CONSTRAINT "PK_threshold_settings" PRIMARY KEY (device_id);


--
-- Name: IX_alert_episodes_closed_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_alert_episodes_closed_at" ON public.alert_episodes USING btree (closed_at);


--
-- Name: IX_alert_episodes_device_id_opened_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_alert_episodes_device_id_opened_at" ON public.alert_episodes USING btree (device_id, opened_at);


--
-- Name: IX_measurements_device_id_measured_at_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_measurements_device_id_measured_at_id" ON public.measurements USING btree (device_id, measured_at, id);


--
-- Name: IX_measurements_device_id_report_id; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX "IX_measurements_device_id_report_id" ON public.measurements USING btree (device_id, report_id);


--
-- Name: IX_measurements_measured_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_measurements_measured_at" ON public.measurements USING btree (measured_at);


--
-- Name: IX_status_requests_device_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_status_requests_device_id" ON public.status_requests USING btree (device_id);


--
-- Name: IX_status_requests_requested_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX "IX_status_requests_requested_at" ON public.status_requests USING btree (requested_at);


--
-- Name: alert_episodes FK_alert_episodes_devices_device_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_episodes
    ADD CONSTRAINT "FK_alert_episodes_devices_device_id" FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE CASCADE;


--
-- Name: alert_states FK_alert_states_devices_device_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_states
    ADD CONSTRAINT "FK_alert_states_devices_device_id" FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE CASCADE;


--
-- Name: measurements FK_measurements_devices_device_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT "FK_measurements_devices_device_id" FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE CASCADE;


--
-- Name: status_requests FK_status_requests_devices_device_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.status_requests
    ADD CONSTRAINT "FK_status_requests_devices_device_id" FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE CASCADE;


--
-- Name: threshold_settings FK_threshold_settings_devices_device_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.threshold_settings
    ADD CONSTRAINT "FK_threshold_settings_devices_device_id" FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict khhUdkgBNrxMZVXhpJTPdA2YW1Q0cUX91ksME0DysqhCmIMnd4PSD17v6Ph646K

