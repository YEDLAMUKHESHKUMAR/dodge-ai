const express = require("express");
const dataLoaderService = require("../services/ingestion/dataLoaderService");
const entityModelService = require("../services/models/entityModelService");
const normalizationService = require("../services/normalization/normalizationService");
const processStateService = require("../services/processState/processStateService");
const queryService = require("../services/queries/queryService");
const relationshipService = require("../services/relationships/relationshipService");

const router = express.Router();

router.get("/", async (req, res, next) => {
  try {
    const summary = await dataLoaderService.getDatasetSummary();

    res.json({
      ok: true,
      message: "ERP explorer backend is running",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

router.get("/normalization", async (req, res, next) => {
  try {
    const summary = await normalizationService.getNormalizationSummary();

    res.json({
      ok: true,
      message: "Normalization layer is ready",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

router.get("/entities", async (req, res, next) => {
  try {
    const summary = await entityModelService.getCanonicalEntitySummary();

    res.json({
      ok: true,
      message: "Canonical entities are ready",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

router.get("/relationships", async (req, res, next) => {
  try {
    const summary = await relationshipService.getRelationshipSummary();

    res.json({
      ok: true,
      message: "Relationship layer is ready",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

router.get("/process-states", async (req, res, next) => {
  try {
    const summary = await processStateService.getProcessStateSummary();

    res.json({
      ok: true,
      message: "Process-state layer is ready",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

router.get("/queries", async (req, res, next) => {
  try {
    const summary = await queryService.getQuerySummary();

    res.json({
      ok: true,
      message: "Query layer is ready",
      data: summary,
    });
  } catch (error) {
    next(error);
  }
});

module.exports = router;
