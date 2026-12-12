// hc1_veridant_courtyard: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Veridant reflecting pool with shallow refraction and courtyard reflections";

#include "sbox/pass.slangh"

Mode( Forward );
    #include "common/features.hlsl"

    #define S_SPECULAR 1
    #define S_TRANSLUCENT 1
    #include "common/shared.hlsl"

struct VertexInput
{
    #include "common/vertexinput.hlsl"
};
struct PixelInput
{
    #include "common/pixelinput.hlsl"
};
#if ( PROGRAM == VFX_PROGRAM_VS )
    #include "common/vertex.hlsl"
    [shader( "vertex" )] PixelInput MainVs(VertexInput input) { return FinalizeVertex(ProcessVertex(input)); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #define BLEND_MODE_ALREADY_SET 1
    #define DEPTH_STATE_ALREADY_SET 1
    #include "common/pixel.hlsl"
    BoolAttribute(DoNotCastShadows, true);
    BoolAttribute(bWantsFBCopyTexture, true);
    RenderState(DepthWriteEnable, false);
    RenderState(DepthEnable, true);
    RenderState(BlendEnable, true);
    RenderState(SrcBlend, ONE);
    RenderState(DstBlend, INV_SRC_ALPHA);
    RenderState(SrcBlendAlpha, ONE);
    RenderState(DstBlendAlpha, INV_SRC_ALPHA);
    RenderState(CullMode, NONE);
    SamplerState FlowSampler < Filter(ANISO); AddressU(WRAP); AddressV(WRAP); >;
    SamplerState RefractionSampler < Filter(MIN_MAG_MIP_LINEAR); AddressU(CLAMP); AddressV(CLAMP); >;
    Texture2D g_tFrameBufferCopyTexture < Attribute("FrameBufferCopyTexture"); SrgbRead(false); >;
    CreateInputTexture2D(NormalA, Linear, 8, "", "_normal", "Water", Default3(.5,.5,1));
    CreateInputTexture2D(NormalB, Linear, 8, "", "_normal", "Water", Default3(.5,.5,1));
    Texture2D g_tNormalA < Channel(RGB, Box(NormalA), Linear); OutputFormat(BC7); SrgbRead(false); >;
    Texture2D g_tNormalB < Channel(RGB, Box(NormalB), Linear); OutputFormat(BC7); SrgbRead(false); >;
    float3 g_vWaterColor < UiType(Color); Default3(.035,.085,.073); UiGroup("Water"); >;
    float g_flAbsorptionDistance < Default(95); Range(40,500); UiGroup("Water"); >;
    float g_flWaterRoughness < Default(.065); Range(.04,.4); UiGroup("Water"); >;
    float g_flReflectionStrength < Default(.10); Range(0,1); UiGroup("Water"); >;

    CreateInputTexture2D(FountainCaustics, Linear, 8, "", "", "Caustics", Default4(1,1,1,1));
    Texture2D g_tFountainCaustics < Channel(RGBA, Box(FountainCaustics), Linear); OutputFormat(BC7); SrgbRead(false); >;
    TextureAttribute(FountainCaustics, g_tFountainCaustics);
    float g_flCausticsStrength < Default(.3); Range(0,1); UiGroup("Caustics"); >;
    float g_flCausticsBrightness < Default(5); Range(0,16); UiGroup("Caustics"); >;
    float g_flCausticsScale < Default(42); Range(8,256); UiGroup("Caustics"); >;

    float BasinCaustics(float2 position)
    {
        // Two counter-moving layers follow staging LightModulators.hlsl caustics.
        float2 uv = position / g_flCausticsScale;
        float time = g_flTime * .65;
        float2 wobble = sin(uv.yx * 6.2831853 + time * float2(.8,-.63)) * .012;
        float2 uvA = uv + wobble + frac(time * float2(.035,.017));
        float2 uvB = float2(-uv.y,uv.x) * 1.13 + float2(.37,.61)
                   - wobble.yx - frac(time * float2(.025,.031));
        float4 pattern = min(g_tFountainCaustics.Sample(FlowSampler,uvA),
                             g_tFountainCaustics.Sample(FlowSampler,uvB));
        float light = max(pattern.r,max(pattern.g,pattern.b)) * g_flCausticsBrightness;
        return lerp(1,clamp(light,.65,2.4),g_flCausticsStrength * pattern.a);
    }

    // Project a reflection into the current opaque pass. The courtyard walls
    // give us a first estimate without marching across the whole depth buffer.
    float3 CourtyardReflection(float3 pos, float3 dir, float3 probe)
    {
        float2 side = lerp(float2(-320,-560),float2(184,200),step(0.0,dir.xy));
        float2 travel = abs(side-pos.xy)/max(abs(dir.xy),.001);
        float distanceAlongRay = min(540.0,min(travel.x,travel.y));
        // The exposed boulder interrupts the far reflection. Use its fitted
        // ellipsoid only as a depth seed, then resolve against the visible rock.
        float3 invRadius = 1.0/float3(34,33,24);
        float3 origin = (pos-float3(-39,-8,1))*invRadius;
        float3 ray = dir*invRadius;
        float aa = dot(ray,ray);
        float bb = dot(ray,origin);
        float det = bb*bb-aa*(dot(origin,origin)-1);
        if(det>0 && bb<0)
            distanceAlongRay = min(distanceAlongRay,max(.2,(-bb-sqrt(det))/aa));
        float2 uv = 0;
        float3 hit = 0;
        float3 target = 0;
        float xyScale = rcp(max(.05,dot(dir.xy,dir.xy)));
        // Reproject at the sampled depth for the columns, open doors and stairs.
        [unroll]
        for(int i=0;i<3;++i)
        {
            target = pos+dir*distanceAlongRay;
            float4 projected = Position3WsToPs(target);
            uv = .5+float2(.5,-.5)*projected.xy/max(.001,projected.w);
            hit = Depth::GetWorldPosition(saturate(uv)/g_vInvViewportSize);
            distanceAlongRay = clamp(dot(hit.xy-pos.xy,dir.xy)*xyScale,1.0,600.0);
        }
        // At silhouettes, offscreen or looking into the bed, fade back to the probe.
        float2 border = min(uv,1-uv);
        float confidence = smoothstep(.006,.09,min(border.x,border.y));
        confidence *= 1-smoothstep(10,55,length(hit-target));
        confidence *= smoothstep(.1,5.0,hit.z-pos.z)*smoothstep(.0,.07,dir.z);
        float2 lookup = saturate(uv)*g_vFrameBufferCopyInvSizeAndUvScale.zw;
        float3 local = g_tFrameBufferCopyTexture.SampleLevel(RefractionSampler,lookup,0).rgb;
        return lerp(probe,min(local,5.0),confidence);
    }

    [shader( "pixel" )] float4 MainPs(PixelInput input) : SV_Target0
    {
        Material water = Material::Init(input);
        float3 world = water.WorldPosition;
        float2 p = world.xy;
        float3 a = DecodeNormal(g_tNormalA.Sample(FlowSampler,p/56+float2(.004,-.006)*g_flTime).xyz);
        float3 b = DecodeNormal(g_tNormalB.Sample(FlowSampler,p/37+float2(-.005,.003)*g_flTime).xyz);
        float2 quiet = float2(cos(dot(p,float2(.19,.067))-g_flTime*.70),
                             sin(dot(p,float2(-.082,.165))+g_flTime*.51))*.012;
        water.Normal = normalize(float3(a.xy*.115+b.xy*.085+quiet,1));
        // Derivative variance softens unresolved fine ripples instead of shimmering.
        float variance = dot(ddx(water.Normal),ddx(water.Normal))+dot(ddy(water.Normal),ddy(water.Normal));
        water.Roughness = sqrt(g_flWaterRoughness*g_flWaterRoughness+min(variance*.3,.025));
        water.Metalness = 0;
        water.AmbientOcclusion = 1;
        float3 bed = Depth::GetWorldPosition(input.vPositionSs.xy);
        float depth = max(0,world.z-bed.z);
        float contact = smoothstep(0,.55,depth);
        float path = min(length(world-bed),160);
        float3 transmission = exp(-path*float3(1.4,.78,.92)/max(g_flAbsorptionDistance,1));
        float3 view = g_matViewToProjection[3].w != 0 ? -g_vCameraDirWs : normalize(g_vCameraPositionWs-world);
        float ndotv = saturate(abs(dot(view,water.Normal)));
        const float f0 = .02037;
        float fresnel = saturate(CalcBRDFReflectionFactor(ndotv,water.Roughness,f0).x);
        float3 through = transmission*(1-fresnel);
        float minimumThrough = min(through.x,min(through.y,through.z));
        water.Opacity = 1-minimumThrough;
        water.Albedo = g_vWaterColor*(1-transmission);
        CombinerInput ci = ShadingModelStandard::MaterialToCombinerInput(water);
        ci.vSpecularColor = f0.xxx;
        ci.vRoughness = water.Roughness.xx;
        LightingTerms_t lighting = InitLightingTerms();
        ComputeDirectLighting(lighting,ci);
        float3 ambient = AmbientLight::From(world,input.vPositionSs,water.Normal);
        float3 probe = EnvMap::From(world,input.vPositionSs,water.Normal,water.Roughness.xx);
        float3 reflected = reflect(-view,water.Normal);
        float3 reflection = CourtyardReflection(world,reflected,probe*.63)
                           * fresnel*g_flReflectionStrength;
        float2 screen = CalculateViewportUv(input.vPositionSs.xy);
        float2 wobble = mul(g_matWorldToView,float4(water.Normal-float3(0,0,1),0)).xy*.017*saturate(depth/12);
        float2 displaced = saturate(screen+float2(wobble.x,-wobble.y));
        float3 shiftedBed = Depth::GetWorldPosition(displaced/g_vInvViewportSize);
        // Refraction may not pull the dry coping or exposed rocks into the pool.
        if(shiftedBed.z > world.z-.05)
        {
            displaced=screen;
            shiftedBed=bed;
        }
        float2 bufferUv = displaced*g_vFrameBufferCopyInvSizeAndUvScale.zw;
        float3 behind = g_tFrameBufferCopyTexture.SampleLevel(RefractionSampler,bufferUv,0).rgb;
        behind *= lerp(1,BasinCaustics(shiftedBed.xy),smoothstep(.1,1.0,depth));
        float3 originalBehind = g_tFrameBufferCopyTexture.SampleLevel(RefractionSampler,
                                screen*g_vFrameBufferCopyInvSizeAndUvScale.zw,0).rgb;
        float3 refracted = behind*max(through-minimumThrough.xxx,0)
                         +(behind-originalBehind)*minimumThrough;
        float3 lit = (lighting.vDiffuse.rgb+ambient)*ci.vDiffuseColor.rgb
                   + lighting.vSpecular.rgb+reflection+refracted;
        // The opaque scene behind the water has already been fogged.
        float3 fogged = Fog::Apply(world,input.vPositionSs.xy,lit);
        float3 scatter = Fog::Apply(world,input.vPositionSs.xy,float3(0,0,0));
        return float4(max(0,fogged-scatter*(1-water.Opacity)),water.Opacity)*contact;
    }

#endif // PS
