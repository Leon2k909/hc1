// forestbase_lamp: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Forest Base warm diffused fixture glass";

#include "sbox/pass.slangh"

Mode( Forward );
    #include "common/features.hlsl"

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
    [shader( "vertex" )] PixelInput MainVs(VertexInput i) { return FinalizeVertex(ProcessVertex(i)); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #include "common/pixel.hlsl"
    [shader( "pixel" )] float4 MainPs(PixelInput i) : SV_Target0
    {
        Material m=Material::From(i);
        // A uniform opal diffuser stays stable when a distant fixture is only
        // a few pixels tall. Repeated UV borders had no minification filter.
        m.Albedo=float3(.3,.25,.2);
        m.Emission=float3(3.5,2.5,1.5);
        m.Metalness=0;
        m.Roughness=.8;
        m.Opacity=1;
        return ShadingModelStandard::Shade(i,m);
    }

#endif // PS

