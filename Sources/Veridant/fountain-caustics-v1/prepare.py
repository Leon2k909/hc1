"""Fountain-only refraction caustics using staging water animation semantics."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"output/veridant/fountain-caustics-v1"
STAGE=OUT/"stage/Assets"
shader=ROOT/"Assets/shaders/hc1_veridant_pool_v2.shader"
source=shader.read_text()
source=source.replace("Veridant shallow reflecting water with filtered ripples and depth-correct refraction",
                      "Veridant fountain water with basin-confined animated caustics")
source=source.replace("    float4 MainPs(PixelInput input)", """    CreateInputTexture2D(FountainCaustics, Linear, 8, "", "", "Caustics", Default4(1,1,1,1));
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

    float4 MainPs(PixelInput input)""")
source=source.replace("a.xy*.18+b.xy*.13+quiet","a.xy*.14+b.xy*.10+quiet")
source=source.replace("        float3 originalBehind =",
    "        behind *= lerp(1,BasinCaustics(shiftedBed.xy),smoothstep(.1,1.0,depth));\n"
    "        float3 originalBehind =")
target=STAGE/"shaders/hc1_fountain_caustics_v1.shader"
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(source)
material=(ROOT/"Assets/materials/veridant/fountain_deep_water.vmat").read_text()
material=material.replace("shaders/hc1_veridant_pool_v2.shader","shaders/hc1_fountain_caustics_v1.shader")
material=material.replace("TextureNormalA", "NormalA").replace("TextureNormalB", "NormalB")
material=material.replace('    g_flAbsorptionDistance "14"','    g_flAbsorptionDistance "20"')
material=material.replace("}",'    FountainCaustics "materials/veridant/fountain-caustics-v1/caustics.png"\n'
    '    g_flCausticsStrength "0.35"\n    g_flCausticsBrightness "5"\n    g_flCausticsScale "42"\n}')
target=STAGE/"materials/veridant/fountain-caustics-v1/water.vmat"
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(material)
(target.parent/"caustics.png").write_bytes((Path(__file__).parent/"engine-caustics.png").read_bytes())
print("Staged fountain-only shader and material.")
