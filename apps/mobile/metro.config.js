const { getDefaultConfig } = require("expo/metro-config");
const exclusionList = require("metro-config/src/defaults/exclusionList");

const config = getDefaultConfig(__dirname);
config.resolver.blockList = exclusionList([
  ...[config.resolver.blockList].flat().filter(Boolean),
  /(^|[/\\])\.tools([/\\]|$)/,
]);

module.exports = config;
