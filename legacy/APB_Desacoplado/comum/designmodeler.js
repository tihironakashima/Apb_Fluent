// APB: esbocos nativos para DesignModeler. Todas as dimensoes em mm.
// Em uma geometria NOVA: Units > Millimeter; File > Run Script.
// Resultado: 12 ESBOCOS fechados no plano XY, ainda SEM superficies.
// Para superficies prontas, importe geometria.step em vez deste script.
// Para trabalhar com esbocos: Concept > Surfaces From Sketches,
// um esboco por operacao, Add Frozen, Generate. Depois Save Project.
// Nao execute sobre o STEP importado ou repita na mesma geometria.
// Nao cria malha, Named Selections ou condicoes de contorno.
// Conferido fora do ANSYS; execucao no DesignModeler 15 ainda nao verificada.
// API: https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/wb_dm/dmScriptFeaExample.html
// API: https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/wb_dm/dmScriptSketchFunc.html

// PARAMETROS. Alterar aqui muda SOMENTE esta geometria, nao os CAS/MSH.
var APB = {
    "altura_cavidade": 1400.0,
    "largura_cavidade": 1200.0,
    "centro_bancada": 600.0,
    "comprimento_util": 300.0,
    "espessura_flange": 87.0,
    "raio_flange": 195.0,
    "raio_porta": 3.0,
    "espessura_manta": 1.4,
    "raios_tubos": [
        16.51,
        24.13,
        45.06,
        50.8,
        81.99,
        88.9,
        123.955,
        136.525
    ]
};

function retangulo(x0, x1, r0, r1) {
    return [[x0,r0], [x1,r0], [x1,r1], [x0,r1]];
}

function contornosAPB(p) {
    var r = p.raios_tubos;
    if (r.length != 8) throw new Error("Informe os oito raios dos quatro tubos.");
    var i;
    for (i=0; i<r.length; i++) {
        if (!(r[i]>0) || (i>0 && !(r[i]>r[i-1])))
            throw new Error("Raios dos tubos fora de ordem.");
    }
    var top = p.centro_bancada-p.comprimento_util/2-p.espessura_flange;
    var a = top+p.espessura_flange;
    var b = a+p.comprimento_util;
    var bot = b+p.espessura_flange;
    var ro = r[7]+p.espessura_manta;
    var port = p.raio_porta;
    if (!(top>0 && bot<p.altura_cavidade && port>0 && port<r[0]
          && p.comprimento_util>0 && p.espessura_flange>0
          && ro>r[7] && ro<p.raio_flange && p.raio_flange<p.largura_cavidade/2))
        throw new Error("Dimensoes incompativeis da bancada/cavidade.");
    var s = [["fluid_internal", [[top,0],[bot,0],[bot,port],[b,port],
              [b,r[0]],[a,r[0]],[a,port],[top,port]]]];
    var ann = ["a","b","c"];
    for (i=0; i<4; i++) {
        s.push(["csg"+(i+1), retangulo(a,b,r[2*i],r[2*i+1])]);
        if (i<3) s.push(["fluid_"+ann[i], retangulo(a,b,r[2*i+1],r[2*i+2])]);
    }
    s.push(["manta", retangulo(a,b,r[7],ro)]);
    s.push(["flange_top", retangulo(top,a,port,p.raio_flange)]);
    s.push(["flange_bottom", retangulo(b,bot,port,p.raio_flange)]);
    s.push(["air_cavity", [[0,0],[top,0],[top,p.raio_flange],
            [a,p.raio_flange],[a,ro],[b,ro],[b,p.raio_flange],
            [bot,p.raio_flange],[bot,0],[p.altura_cavidade,0],
            [p.altura_cavidade,p.largura_cavidade/2],[0,p.largura_cavidade/2]]]);
    return s;
}

// Fail before creating anything if the session has different units.
if (agb.GetSessionLengthUnit() != agc.UnitMillimeter)
    throw new Error("Selecione Units > Millimeter e execute novamente.");

var planoAPB = agb.GetXYPlane();
agb.SetActivePlane(planoAPB);
var regioesAPB = contornosAPB(APB);
var esbocosAPB = [];
for (var k=0; k<regioesAPB.length; k++) {
    var pontos = regioesAPB[k][1];
    var sk = planoAPB.NewSketch();
    sk.Name = regioesAPB[k][0];
    var linhas = [];
    for (var j=0; j<pontos.length; j++) {
        var q = pontos[j];
        var t = pontos[(j+1)%pontos.length];
        linhas.push(sk.Line(q[0],q[1],t[0],t[1]));
    }
    // Constrain each loop itself; no constraints between different regions.
    for (var j=0; j<linhas.length; j++) {
        var t = pontos[(j+1)%pontos.length];
        if (pontos[j][1] == t[1]) planoAPB.HorizontalCon(linhas[j]);
        else planoAPB.VerticalCon(linhas[j]);
        planoAPB.CoincidentCon(linhas[j].End,t[0],t[1],
                              linhas[(j+1)%linhas.length].Base,t[0],t[1]);
    }
    planoAPB.EvalDimCons();
    agb.Regen();
    esbocosAPB.push(sk);
}
// X axial positivo para BAIXO; Y e o raio. Nao revolve nem extruda para o caso 2D.
// Agora crie superficies separadas e salve o projeto no Workbench.
