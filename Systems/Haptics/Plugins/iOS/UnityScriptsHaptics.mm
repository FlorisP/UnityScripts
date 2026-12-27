#import <CoreHaptics/CoreHaptics.h>

static CHHapticEngine *engine;
static id<CHHapticPatternPlayer> continuousPlayer;

static CHHapticDynamicParameter *IntensityControl(float intensity)
{
    return [[CHHapticDynamicParameter alloc]
        initWithParameterID:CHHapticDynamicParameterIDHapticIntensityControl
        value:intensity relativeTime:0];
}

static id<CHHapticPatternPlayer> Play(CHHapticEventType type, float intensity, float duration)
{
    if (![CHHapticEngine capabilitiesForHardware].supportsHaptics)
        return nil;

    if (!engine)
    {
        engine = [[CHHapticEngine alloc] initAndReturnError:nullptr];
        engine.playsHapticsOnly = YES;
        engine.autoShutdownEnabled = YES;
    }

    if (![engine startAndReturnError:nullptr])
        return nil;

    bool continuous = type == CHHapticEventTypeHapticContinuous;
    CHHapticEventParameter *strength = [[CHHapticEventParameter alloc]
        initWithParameterID:CHHapticEventParameterIDHapticIntensity value:(continuous ? 1.0f : intensity)];
    CHHapticEventParameter *sharpness = [[CHHapticEventParameter alloc]
        initWithParameterID:CHHapticEventParameterIDHapticSharpness value:0.2f];
    NSArray *eventParameters = @[strength, sharpness];
    CHHapticEvent *event = continuous
        ? [[CHHapticEvent alloc] initWithEventType:type parameters:eventParameters relativeTime:0 duration:duration]
        : [[CHHapticEvent alloc] initWithEventType:type parameters:eventParameters relativeTime:0];
    NSArray *patternParameters = continuous ? @[IntensityControl(intensity)] : @[];
    CHHapticPattern *pattern = [[CHHapticPattern alloc]
        initWithEvents:@[event] parameters:patternParameters error:nullptr];
    if (!pattern)
        return nil;

    id<CHHapticPatternPlayer> player = [engine createPlayerWithPattern:pattern error:nullptr];
    return [player startAtTime:0 error:nullptr] ? player : nil;
}

extern "C" void UnityScriptsHapticPulse(float intensity)
{
    if (@available(iOS 13.0, *))
        Play(CHHapticEventTypeHapticTransient, intensity, 0);
}

extern "C" void UnityScriptsHapticStop()
{
    if (@available(iOS 13.0, *))
    {
        [continuousPlayer stopAtTime:0 error:nullptr];
        continuousPlayer = nil;
    }
}

extern "C" int UnityScriptsHapticStart(float intensity, float duration)
{
    if (@available(iOS 13.0, *))
    {
        UnityScriptsHapticStop();
        continuousPlayer = Play(CHHapticEventTypeHapticContinuous, intensity, duration);
        return continuousPlayer != nil;
    }
    return 0;
}

extern "C" int UnityScriptsHapticUpdate(float intensity)
{
    if (@available(iOS 13.0, *))
    {
        return [continuousPlayer sendParameters:@[IntensityControl(intensity)] atTime:0 error:nullptr];
    }
    return 0;
}