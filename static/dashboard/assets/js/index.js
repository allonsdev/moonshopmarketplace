$(function() {

    Jknob();

    // progress bars
    $('.progress .progress-bar').progressbar({
            display_text: 'none'
    });




    // notification popup
    toastr.options.closeButton = true;
    toastr.options.positionClass = 'toast-bottom-right';
    toastr.options.showDuration = 1000;
    toastr['info']('Hello, welcome to Zimbabwe Moonshop Market, a unique informal marketplace');

});

function Jknob() {
    $('.knob').knob({
        draw: function() {
        }
    });
}