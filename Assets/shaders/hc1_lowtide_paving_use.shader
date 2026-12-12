// hc1_lowtide_paving_use: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide granite: nine-millimetre joints, rounded arrises and distance-limited relief";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth, S_MODE_DEPTH );
Mode( ToolsShadingComplexity, "tools_shading_complexity.shader" );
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
    [shader( "vertex" )] PixelInput MainVs( VertexInput input ) { return FinalizeVertex( ProcessVertex( input ) ); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #define CUSTOM_TEXTURE_FILTERING 1
    SamplerState TextureFiltering < Filter( ANISOTROPIC ); MaxAniso( 8 ); AddressU( WRAP ); AddressV( WRAP ); >;
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    CreateInputTexture2D( TextureHeight, Linear, 8, "", "_height", "Paving", Default( 1 ) );
    Texture2D g_tHeight < Channel( R, Box( TextureHeight ), Linear ); OutputFormat( ATI1N ); SrgbRead( false ); >;
    float4 g_vPavingRegion < Default4( 0, 0, 1, 1 ); UiGroup( "Paving" ); >;
    float2 g_vPavingScale < Default2( 1, 1 ); UiGroup( "Paving" ); >;
    float g_flReliefDepth < Default( .35433071 ); Range( 0, 1 ); UiGroup( "Paving" ); >;
    float2 g_vReliefFade < Default2( 300, 850 ); UiGroup( "Paving" ); >;

    float2 AtlasUv( float2 repeat )
    {
        return g_vPavingRegion.xy + frac( repeat ) * g_vPavingRegion.zw;
    }

    float PavingDepth( float2 repeat, float2 dx, float2 dy )
    {
        return 1 - g_tHeight.SampleGrad( TextureFiltering, AtlasUv( repeat ), dx, dy ).r;
    }

    float2 TracePaving( float2 repeat, float2 dx, float2 dy, float2 ray, float facing )
    {
        int steps = (int)lerp( 24.0, 8.0, saturate( facing ) );
        float layer = 1.0 / steps;
        float2 delta = ray * layer;
        float2 at = repeat;
        float depth = 0;
        float surface = PavingDepth( at, dx, dy );
        float previous = surface;
        [loop] for ( int step = 0; step < steps && depth < surface; ++step )
        {
            previous = surface - depth;
            at -= delta;
            depth += layer;
            surface = PavingDepth( at, dx, dy );
        }
        float after = surface - depth;
        float weight = saturate( after / min( after - previous, -.00001 ) );
        return lerp( at, at + delta, weight );
    }

    float PavingNoise( float2 p )
    {
        float2 cell = floor( p ), f = frac( p );
        f = f * f * ( 3 - 2 * f );
        float4 h = float4( dot( cell, float2( 127.1, 311.7 ) ),
            dot( cell + float2( 1, 0 ), float2( 127.1, 311.7 ) ),
            dot( cell + float2( 0, 1 ), float2( 127.1, 311.7 ) ),
            dot( cell + 1, float2( 127.1, 311.7 ) ) );
        h = frac( sin( h ) * 43758.5453 );
        return lerp( lerp( h.x, h.y, f.x ), lerp( h.z, h.w, f.x ), f.y );
    }

    float PavingWetness( float2 ground )
    {
        // Rotated octaves avoid the square outlines of coarse wetness cells.
        float2 a = float2( ground.x * .80 - ground.y * .60, ground.x * .60 + ground.y * .80 );
        float2 b = float2( ground.x * .36 + ground.y * .93, -ground.x * .93 + ground.y * .36 );
        float broad = PavingNoise( a / 270 + 13.7 );
        float medium = PavingNoise( b / 115 + 42.1 );
        float fine = PavingNoise( ground / 48 + 7.4 );
        float patches = broad * .48 + medium * .34 + fine * .18;
        return smoothstep( .31, .73, patches );
    }

    CreateInputTexture2D( TexturePavingUse, Linear, 8, "", "_use", "Paving use", Default3( 0, 0, 0 ) );
    Texture2D g_tPavingUse < Channel( RGB, Box( TexturePavingUse ), Linear ); OutputFormat( BC7 ); SrgbRead( false ); >;
    SamplerState PavingUseSampler < Filter( MIN_MAG_MIP_LINEAR ); AddressU( CLAMP ); AddressV( CLAMP ); >;
    float4 g_vPavingUseBounds < Default4( -2800, -1700, 5600, 3200 ); >;
    float g_flPavingUse < Default( 0 ); Range( 0, 1 ); >;

    float3 PavingUse( PixelInput input, float3 world )
    {
        float2 plan = float2( -world.y, world.x );
        float2 uv = ( plan - g_vPavingUseBounds.xy ) / g_vPavingUseBounds.zw;
        uv.y = 1 - uv.y;
        // Derivatives remain defined across every surface and atlas boundary.
        float2 dx = ddx( uv ), dy = ddy( uv );
        float scope = ( abs( world.z ) < .1 && input.vNormalWs.z > .98
            && all( uv >= 0 ) && all( uv <= 1 ) ) ? g_flPavingUse : 0;
        float3 use = g_tPavingUse.SampleGrad( PavingUseSampler, uv, dx, dy ).rgb;
        return use * scope;
    }

    [shader( "pixel" )] float4 MainPs( PixelInput input ) : SV_Target0
    {
        Material material = Material::Init( input );
        #if !S_MODE_DEPTH
        float2 repeat = input.vTextureCoords.xy * g_vPavingScale;
        float2 rx = ddx( repeat ), ry = ddy( repeat );
        // Every atlas sample uses derivatives from BEFORE frac and ray marching.
        float2 dx = rx * g_vPavingRegion.zw;
        float2 dy = ry * g_vPavingRegion.zw;
        float3 n = normalize( input.vNormalWs );
        float3 toCamera = g_vCameraPositionWs - material.WorldPosition;
        float distance = length( toCamera );
        float3 view = toCamera / max( distance, .001 );
        float facing = dot( view, n );
        float fade = 1 - smoothstep( g_vReliefFade.x, g_vReliefFade.y, distance );
        // Evaluate the derivatives outside divergent control flow. This basis
        // respects existing mirrored UVs and measures depth in engine inches.
        float3 px = ddx( material.WorldPosition ), py = ddy( material.WorldPosition );
        float3 a = cross( py, n ), b = cross( n, px );
        float determinant = dot( px, a );
        [branch] if ( fade > .001 && g_flReliefDepth > 0 && facing > .01 && abs( determinant ) > 1e-10 )
        {
            float3 gu = ( rx.x * a + ry.x * b ) / determinant;
            float3 gv = ( rx.y * a + ry.y * b ) / determinant;
            float2 ray = float2( dot( view, gu ), dot( view, gv ) );
            ray *= g_flReliefDepth * fade / max( facing, .16 );
            // Suppress subpixel relief before it can sparkle in distant views.
            float pixels = length( ray / max( abs( rx ) + abs( ry ), .00001 ) );
            float resolved = smoothstep( .35, 1.25, pixels );
            [branch] if ( resolved > .001 )
                repeat = TracePaving( repeat, dx, dy, ray * resolved, facing );
        }
        float2 uv = AtlasUv( repeat );
        float4 color = g_tColor.SampleGrad( TextureFiltering, uv, dx, dy );
        float4 normal = g_tNormal.SampleGrad( TextureFiltering, uv, dx, dy );
        float4 rma = g_tRma.SampleGrad( TextureFiltering, uv, dx, dy );
        material.Albedo = color.rgb * g_flTintColor * input.vVertexColor.rgb;
        material.Normal = TransformNormal( DecodeNormal( normal.xyz ), input.vNormalWs, input.vTangentUWs, input.vTangentVWs );
        float2 ground = material.WorldPosition.xy;
        float wet = PavingWetness( ground );
        float3 use = PavingUse( input, material.WorldPosition );
        wet = max( wet, use.g * .88 );
        material.Albedo *= lerp( .91, 1.02, PavingNoise( ground / 390 + 9 ) );
        material.Albedo *= lerp( 1, .52, wet );
        material.Roughness = lerp( rma.r, max( .23, rma.r * .38 ), wet );
        // Concentrate settled grit in existing joints without baking lighting into the data.
        float joint = 1 - smoothstep( .72, .98, rma.b );
        float grit = use.r * lerp( .35, 1.0, joint );
        material.Albedo *= lerp( float3( 1, 1, 1 ), float3( .56, .51, .42 ), grit );
        material.Roughness = min( 1, material.Roughness + grit * .05 * ( 1 - wet ) );
        material.AmbientOcclusion = rma.b;
        material.TintMask = normal.a;
        material.TextureCoords = uv;
        #endif
        material.Metalness = 0;
        material.Transmission = 0;
        material.Opacity = 1;
        return ShadingModelStandard::Shade( input, material );
    }

#endif // PS

