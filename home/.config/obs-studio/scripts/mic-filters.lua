-- Turns the filters of a microphone off while it is muted and on again when it
-- is unmuted. OBS keeps running audio filters on a muted source, and RNNoise
-- alone is about half of the CPU time OBS needs for a 1080p60 VAAPI recording.

local obs = obslua

local function is_mic(source)
  return obs.obs_source_get_unversioned_id(source) == "pulse_input_capture"
end

local function sync(source, muted)
  local filters = obs.obs_source_enum_filters(source)
  if filters == nil then return end
  for _, filter in ipairs(filters) do
    if obs.obs_source_enabled(filter) == muted then
      obs.obs_source_set_enabled(filter, not muted)
    end
  end
  obs.source_list_release(filters)
end

local function on_mute(cd)
  local source = obs.calldata_source(cd, "source")
  if source ~= nil then sync(source, obs.calldata_bool(cd, "muted")) end
end

local function watch(source)
  if source ~= nil and is_mic(source) then
    obs.signal_handler_connect(obs.obs_source_get_signal_handler(source), "mute", on_mute)
    sync(source, obs.obs_source_muted(source))
  end
end

local function on_create(cd)
  watch(obs.calldata_source(cd, "source"))
end

local function each_source(f)
  local sources = obs.obs_enum_sources()
  if sources == nil then return end
  for _, source in ipairs(sources) do f(source) end
  obs.source_list_release(sources)
end

-- While a scene collection loads, a source is created and muted before it gets
-- its filters, so the states are brought in line once loading has finished.
local function on_event(event)
  if event == obs.OBS_FRONTEND_EVENT_FINISHED_LOADING
    or event == obs.OBS_FRONTEND_EVENT_SCENE_COLLECTION_CHANGED then
    each_source(function(source)
      if is_mic(source) then sync(source, obs.obs_source_muted(source)) end
    end)
  end
end

function script_description()
  return "Runs microphone filters (noise suppression) only while the microphone is unmuted."
end

function script_load()
  each_source(watch)
  obs.signal_handler_connect(obs.obs_get_signal_handler(), "source_create", on_create)
  obs.obs_frontend_add_event_callback(on_event)
end
